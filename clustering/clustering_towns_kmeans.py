from pathlib import Path
from typing import Literal, Sequence
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

MetricSuffix = Literal["_min", "_max", "_mean", "_uncompliant_share"]
VALID_METRICS: tuple[MetricSuffix, ...] = ("_min", "_max", "_mean", "_uncompliant_share")
QUANT_SUFFIXES: tuple[str, ...] = ("_min", "_max", "_mean")


def cluster_towns(
    df: pd.DataFrame | None = None,
    data_path: str | Path = "clustering/outputs/town_metrics_top20_2025.csv",
    output_path: str | Path | None = "clustering/outputs/town_top20_clusters.csv",
    k: int = 6,
    metric_types: MetricSuffix | Sequence[MetricSuffix] = ("_mean",),
    random_state: int = 42,
) -> tuple[pd.DataFrame, KMeans]:
    """
    Cluster towns using K-Means on selected aggregated numeric features.

    For quantitative parameters (which have _min/_max/_mean columns), only the
    requested `metric_types` suffixes are kept. For qualitative parameters that
    only have `_uncompliant_share`, that column is always kept.

    Parameters
    ----------
    df : pd.DataFrame, optional
        Pre-loaded town dataset from build_town_dataset. If None, loads from `data_path`.
    data_path : str or Path
        Path to the aggregated town dataset CSV if `df` is not provided.
    output_path : str or Path, optional
        Where to save the resulting dataset with cluster labels. Set to None to skip saving.
    k : int, default=6
        Number of clusters for K-Means.
    metric_types : str or sequence of str, default=("_mean",)
        One or more metric suffixes to keep for quantitative parameters:
        "_min", "_max", "_mean", "_uncompliant_share".
    random_state : int, default=42
        Random seed for reproducibility.

    Returns
    -------
    tuple[pd.DataFrame, KMeans]
        The DataFrame with an added `cluster` column, and the fitted KMeans model.
    """
    if isinstance(metric_types, str):
        selected_suffixes = (metric_types,)
    else:
        selected_suffixes = tuple(metric_types)

    invalid = [m for m in selected_suffixes if m not in VALID_METRICS]
    if not selected_suffixes or invalid:
        raise ValueError(
            f"Invalid metric_types={metric_types}. Choose one or more from {VALID_METRICS}."
        )

    if df is None:
        path = Path(data_path)
        if not path.exists() and Path("outputs/town_metrics_2025.csv").exists():
            path = Path("outputs/town_metrics_2025.csv")
        df = pd.read_csv(path, dtype={"code_insee": str}, low_memory=False)

    result_df = df.copy()

    # Exclude non-feature identifier / geographic columns from clustering[cite: 2]
    exclude_cols = {
        "code_commune",
        "commune_code",
        "insee_code",
        "code_insee",
        "town_id",
        "nom_commune",
        "commune_name",
        "town_name",
        "departement",
        "code_departement",
        "region",
        "latitude",
        "longitude",
        "lat",
        "lon",
        "cluster",
    }

    numeric_cols = [
        col
        for col in result_df.select_dtypes(include=["number"]).columns
        if col.lower() not in exclude_cols
    ]

    # Identify base parameters that have quantitative columns (_min, _max, _mean)[cite: 1]
    quant_bases = set()
    for col in numeric_cols:
        for q_suf in QUANT_SUFFIXES:
            if col.endswith(q_suf):
                quant_bases.add(col[: -len(q_suf)])
                break

    # Filter columns:
    # 1. Quantitative parameters -> keep only chosen `selected_suffixes`
    # 2. Qualitative-only parameters (only `_uncompliant_share`, no _min/_max/_mean) -> always keep[cite: 1]
    feature_cols = []
    qualitative_kept = 0
    for col in numeric_cols:
        matched_suffix = next((s for s in VALID_METRICS if col.endswith(s)), None)
        if matched_suffix is None:
            continue

        base_name = col[: -len(matched_suffix)]
        if base_name in quant_bases:
            if matched_suffix in selected_suffixes:
                feature_cols.append(col)
        elif matched_suffix == "_uncompliant_share":
            feature_cols.append(col)
            qualitative_kept += 1

    # Drop columns that are 100% empty (all NaN)
    X = result_df[feature_cols].dropna(axis=1, how="all")

    if X.shape[1] == 0:
        raise ValueError(
            f"No valid non-empty numeric columns found for metric_types={selected_suffixes}."
        )

    print(
        f"Using {X.shape[1]} columns as input for K-Means "
        f"(metric_types={list(selected_suffixes)}, including {qualitative_kept} qualitative uncompliant_share columns)."
    )

    # Impute any missing values with median and standardize features before K-Means[cite: 2]
    pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
            ("kmeans", KMeans(n_clusters=k, n_init="auto", random_state=random_state)),
        ]
    )

    result_df["cluster"] = pipeline.fit_predict(X)
    kmeans_model: KMeans = pipeline.named_steps["kmeans"]

    if output_path is not None:
        out_file = Path(output_path)
        out_file.parent.mkdir(parents=True, exist_ok=True)
        result_df.to_csv(out_file, index=False)

    return result_df, kmeans_model


if __name__ == "__main__":
    # Example usage starting with k = 6[cite: 2]
    clustered_df, model = cluster_towns(k=6, metric_types=["_min", "_max", "_mean", "_uncompliant_share"])
    print(f"Clustered {len(clustered_df)} towns into {model.n_clusters} clusters.")
    print("\nTowns per cluster:")
    print(clustered_df["cluster"].value_counts().sort_index())