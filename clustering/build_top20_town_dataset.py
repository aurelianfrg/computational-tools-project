"""
Aggregates 2025 water quality sample results per town (code_insee) for a
configurable list of target water quality parameters (default: Top 20 most
widely measured parameters across towns), using the raw numeric_value directly
from the dataset (no X/2 substitution for left-censored '<X' results).

Output columns (one row per town indexed by code_insee):
  - Quantitative metrics (Class 'N'):
      <PARAM>_mean, <PARAM>_min, <PARAM>_max, <PARAM>_uncompliant_share
  - Qualitative metrics (Class 'O'):
      <PARAM>_uncompliant_share
"""
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd


def find_repo_root() -> Path:
    """Finds computational-tools-project/ whether run from a .py file or a Jupyter notebook."""
    start = Path(__file__).resolve().parent if "__file__" in globals() else Path.cwd().resolve()
    for path in [start, *start.parents]:
        if (path / "preprocessing").is_dir():
            return path
    raise RuntimeError(f"Could not locate repo root ('preprocessing/' folder) from {start}")


ROOT = find_repo_root()
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))

import preprocessing.water_quality_loading as wql  # noqa: E402
from frequent_items.build_baskets import (  # noqa: E402
    QUALITATIVE_PARAMETERS,
    parse_limits,
)
from preprocessing.water_quality_loading import (  # noqa: E402
    COM_COLUMNS,
    COM_DTYPES,
    PLV_COLUMNS,
    PLV_DTYPES,
    RESULT_COLUMNS,
    RESULT_DTYPES,
    _load,
    load_com,
    load_plv,
    load_result,
)

wql.DATA_DIR = ROOT / "data" / "water_quality"
SAMPLE_DIR = ROOT / "data_samples" / "dis-2025"

# Default input list: Top 20 most widely measured parameters across towns (93.98% - 100.00% coverage)
TOP_20_PARAMETERS: list[str] = [
    "TURBNFU",  # 100.00%
    "ECOLI",    # 100.00%
    "CTF",      # 100.00%
    "STRF",     # 100.00%
    "GT36_44",  # 100.00%
    "GT22_68",  # 100.00%
    "CDT25",    # 100.00%
    "PH",       # 100.00%
    "TEAU",     #  99.67%
    "NO2",      #  99.55%
    "CL2LIB",   #  98.97%
    "ODQ",      #  98.90% (qualitative)
    "NO3",      #  97.69%
    "NH4",      #  97.53%
    "CL2TOT",   #  96.88%
    "ASP",      #  95.48% (qualitative)
    "TH",       #  95.22%
    "CL",       #  94.54%
    "SO4",      #  94.53%
    "TAC",      #  93.98%
]

RESULT_COLS = [
    "sampling_reference",
    "water_parameter_code",
    "parameter_quality_class",
    "numeric_value",
    "quality_limit",
    "quality_reference_value",
]


def load_sample_com(columns=None):
    return _load(
        SAMPLE_DIR / "DIS_COM_UDI_2025.txt",
        COM_COLUMNS,
        COM_DTYPES,
        columns,
        date_columns=["supply_start_date"],
    )


def load_sample_plv(columns=None):
    return _load(
        SAMPLE_DIR / "DIS_PLV_2025_sample.txt",
        PLV_COLUMNS,
        PLV_DTYPES,
        columns,
        date_columns=["sampling_date"],
    )


def load_sample_result(columns=None):
    df = _load(
        SAMPLE_DIR / "DIS_RESULT_2025_sample.txt",
        RESULT_COLUMNS,
        RESULT_DTYPES,
        columns,
    )
    if "numeric_value" in df.columns:
        df["numeric_value"] = pd.to_numeric(df["numeric_value"], errors="coerce")
    return df


def compute_uncompliant_flag(df_result: pd.DataFrame) -> pd.Series:
    """
    Computes a float compliance indicator per measurement row:
      - 1.0 : uncompliant (exceeds legal limit or reference value, or qualitative == 1 'anormal')
      - 0.0 : compliant (within bounds, or qualitative == 0 'normal')
      - NaN : compliance not assessable (no limit/reference defined, missing value, or qualitative == 2 'Non mesuré')
    """
    parse_limits(df_result)

    v = df_result["numeric_value"]
    is_quant = df_result["parameter_quality_class"].eq("N")
    is_qual = df_result["parameter_quality_class"].eq("O") | df_result[
        "water_parameter_code"
    ].isin(QUALITATIVE_PARAMETERS)

    has_bound = (
        df_result["lim_lo"].notna()
        | df_result["lim_hi"].notna()
        | df_result["ref_lo"].notna()
        | df_result["ref_hi"].notna()
    )
    quant_exceeded = (
        (v > df_result["lim_hi"])
        | (v < df_result["lim_lo"])
        | (v > df_result["ref_hi"])
        | (v < df_result["ref_lo"])
    )

    uncompliant = np.full(len(df_result), np.nan, dtype=np.float32)

    valid_quant = (is_quant & v.notna() & has_bound).to_numpy()
    uncompliant[valid_quant] = quant_exceeded.to_numpy()[valid_quant].astype(np.float32)

    valid_qual = (is_qual & v.isin([0, 1])).to_numpy()
    uncompliant[valid_qual] = (v.to_numpy()[valid_qual] == 1).astype(np.float32)

    return pd.Series(uncompliant, index=df_result.index, name="uncompliant")


def build_sample_to_town_map(via_network: bool = True, use_sample: bool = False) -> pd.DataFrame:
    com_loader = load_sample_com if use_sample else load_com
    plv_loader = load_sample_plv if use_sample else load_plv

    if via_network:
        plv = plv_loader(columns=["sampling_reference", "network_code"]).dropna().drop_duplicates()
        com = com_loader(columns=["network_code", "commune_insee_code"]).dropna().drop_duplicates()

        plv["network_code"] = plv["network_code"].str.strip().str.zfill(9)
        com["network_code"] = com["network_code"].str.strip().str.zfill(9)

        sample_towns = (
            plv.merge(com, on="network_code", how="inner")[["sampling_reference", "commune_insee_code"]]
            .drop_duplicates()
        )
    else:
        plv = (
            plv_loader(columns=["sampling_reference", "main_commune_insee_code"])
            .dropna()
            .drop_duplicates()
        )
        sample_towns = plv.rename(columns={"main_commune_insee_code": "commune_insee_code"})

    sample_towns["code_insee"] = sample_towns["commune_insee_code"].str.strip().str.zfill(5)
    return sample_towns[["sampling_reference", "code_insee"]].drop_duplicates()


def build_selected_town_dataset(
    target_parameters: list[str] = TOP_20_PARAMETERS,
    via_network: bool = True,
    use_sample: bool = False,
    output_path: Path | str | None = ROOT / "clustering" / "outputs" / "town_metrics_top20_2025.csv",
) -> pd.DataFrame:
    """
    Builds the aggregated town-level dataset (rows = code_insee) restricted strictly
    to `target_parameters`, using the dataset's raw `numeric_value` directly:
      - Quantitative metrics (Class 'N'): <PARAM>_mean, <PARAM>_min, <PARAM>_max, <PARAM>_uncompliant_share
      - Qualitative metrics (Class 'O'): <PARAM>_uncompliant_share
    """
    if not target_parameters:
        raise ValueError("`target_parameters` must contain at least one parameter code.")

    # Preserve order while deduplicating parameter codes
    target_parameters = list(dict.fromkeys(p.strip().upper() for p in target_parameters))

    print(f"1. Loading sample-to-town mapping (use_sample={use_sample})...")
    sample_towns = build_sample_to_town_map(via_network=via_network, use_sample=use_sample)
    n_total_samples = sample_towns["sampling_reference"].nunique()
    print(f"   Mapped {n_total_samples:,} samples across {sample_towns['code_insee'].nunique():,} towns.")

    print(f"2. Loading RESULT data filtered to {len(target_parameters)} target parameters...")
    res_loader = load_sample_result if use_sample else load_result
    df = res_loader(columns=RESULT_COLS)

    df = df[df["water_parameter_code"].isin(target_parameters)].copy()
    if hasattr(df["water_parameter_code"], "cat"):
        df["water_parameter_code"] = df["water_parameter_code"].cat.remove_unused_categories()

    found_params = set(df["water_parameter_code"].dropna().unique())
    missing_params = [p for p in target_parameters if p not in found_params]
    if missing_params:
        print(f"   Warning: {len(missing_params)} requested parameters not found in data: {missing_params}")

    print("3. Computing compliance flags using dataset numeric_value...")
    df["uncompliant"] = compute_uncompliant_flag(df)

    df = df[
        [
            "sampling_reference",
            "water_parameter_code",
            "parameter_quality_class",
            "numeric_value",
            "uncompliant",
        ]
    ]

    print("4. Joining sample results with towns (code_insee)...")
    merged = df.merge(sample_towns, on="sampling_reference", how="inner")

    is_qual = merged["parameter_quality_class"].eq("O") | merged["water_parameter_code"].isin(
        QUALITATIVE_PARAMETERS
    )
    quant_df = merged[~is_qual].copy()
    qual_df = merged[is_qual].copy()

    parts = []
    if len(quant_df):
        if hasattr(quant_df["water_parameter_code"], "cat"):
            quant_df["water_parameter_code"] = quant_df["water_parameter_code"].cat.remove_unused_categories()
        quant_agg = (
            quant_df.groupby(["code_insee", "water_parameter_code"], observed=True)
            .agg(
                mean=("numeric_value", "mean"),
                min=("numeric_value", "min"),
                max=("numeric_value", "max"),
                uncompliant_share=("uncompliant", "mean"),
            )
            .unstack("water_parameter_code")
        )
        quant_agg.columns = [f"{param}_{stat}" for stat, param in quant_agg.columns]
        parts.append(quant_agg)

    if len(qual_df):
        if hasattr(qual_df["water_parameter_code"], "cat"):
            qual_df["water_parameter_code"] = qual_df["water_parameter_code"].cat.remove_unused_categories()
        qual_agg = (
            qual_df.groupby(["code_insee", "water_parameter_code"], observed=True)
            .agg(uncompliant_share=("uncompliant", "mean"))
            .unstack("water_parameter_code")
        )
        qual_agg.columns = [f"{param}_{stat}" for stat, param in qual_agg.columns]
        parts.append(qual_agg)

    town_df = pd.concat(parts, axis=1)

    # Order columns cleanly in the exact order of `target_parameters`
    ordered_cols = []
    for param in target_parameters:
        for stat in ("mean", "min", "max", "uncompliant_share"):
            col_name = f"{param}_{stat}"
            if col_name in town_df.columns and not town_df[col_name].isna().all():
                ordered_cols.append(col_name)

    town_df = town_df[ordered_cols].sort_index(axis=0)
    town_df.index.name = "code_insee"

    print(f"Done! Final town dataset shape: {town_df.shape[0]:,} towns x {town_df.shape[1]:,} columns.")

    if output_path is not None:
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        town_df.to_csv(output_path)
        print(f"Saved dataset to {output_path}")

    return town_df


if __name__ == "__main__":
    df_towns = build_selected_town_dataset(
        target_parameters=TOP_20_PARAMETERS,
        use_sample=False,
        output_path=ROOT / "clustering" / "outputs" / "town_metrics_top20_2025.csv",
    )
    print(df_towns.iloc[:5, :8])
