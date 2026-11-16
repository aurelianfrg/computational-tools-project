"""
Aggregates 2025 water quality sample results per town (code_insee),
with X/2 half-detection-limit substitution for left-censored '<X' results.

Output columns (one row per town indexed by code_insee):
  - Quantitative metrics (Class 'N'):
      <PARAM>_mean, <PARAM>_min, <PARAM>_max, <PARAM>_uncompliant_share
  - Qualitative metrics (Class 'O'):
      <PARAM>_uncompliant_share
"""
import os
import re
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

RESULT_COLS = [
    "sampling_reference",
    "water_parameter_code",
    "parameter_quality_class",
    "raw_result",
    "numeric_value",
    "quality_limit",
    "quality_reference_value",
]

# Matches left-censored detection strings like "<10", "< 0,05", "<0.1"
_LT_RE = re.compile(r"^\s*<\s*(\d+(?:[.,]\d+)?)\s*$")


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


def substitute_half_detection_limit(df_result: pd.DataFrame) -> pd.Series:
    """
    Replaces left-censored '<X' results in raw_result with X / 2.0
    for quantitative (Class 'N') parameters. All other values keep numeric_value.
    """
    val = df_result["numeric_value"].copy()
    is_quant = df_result["parameter_quality_class"].eq("N")
    raw = df_result["raw_result"].astype("string")

    # Pre-filter to strings starting with '<' so regex runs only on censored rows
    starts_lt = is_quant & raw.str.lstrip().str.startswith("<", na=False)
    extracted = raw[starts_lt].str.extract(_LT_RE)[0]
    has_num = extracted.notna()

    idx_to_replace = extracted[has_num].index
    half_vals = (
        extracted[has_num].str.replace(",", ".", regex=False).astype(float) / 2.0
    )
    val.loc[idx_to_replace] = half_vals
    return val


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


def build_town_metrics_dataset(
    parameters: list[str] | None = None,
    min_sample_coverage: float = 0.0,
    via_network: bool = True,
    use_sample: bool = False,
    output_path: Path | str | None = ROOT / "clustering" / "outputs" / "town_metrics_2025.csv",
) -> pd.DataFrame:
    """
    Builds the aggregated town-level dataset (rows = code_insee, columns = metric statistics)
    and exports it as a CSV file.
    """
    print(f"1. Loading sample-to-town mapping (use_sample={use_sample})...")
    sample_towns = build_sample_to_town_map(via_network=via_network, use_sample=use_sample)
    n_total_samples = sample_towns["sampling_reference"].nunique()
    print(f"   Mapped {n_total_samples:,} samples across {sample_towns['code_insee'].nunique():,} towns.")

    print("2. Loading RESULT data, applying X/2 substitution for '<X', and computing compliance...")
    res_loader = load_sample_result if use_sample else load_result
    df = res_loader(columns=RESULT_COLS)

    if parameters is not None:
        df = df[df["water_parameter_code"].isin(parameters)].copy()
        df["water_parameter_code"] = df["water_parameter_code"].cat.remove_unused_categories()
    elif min_sample_coverage > 0.0:
        min_count = int(min_sample_coverage * n_total_samples)
        counts = df.groupby("water_parameter_code", observed=True)["sampling_reference"].nunique()
        keep_codes = counts[counts >= min_count].index
        df = df[df["water_parameter_code"].isin(keep_codes)].copy()
        df["water_parameter_code"] = df["water_parameter_code"].cat.remove_unused_categories()
        print(f"   Filtered to {len(keep_codes)} metrics with >= {min_sample_coverage:.0%} sample coverage.")

    df["substituted_value"] = substitute_half_detection_limit(df)
    df["uncompliant"] = compute_uncompliant_flag(df)

    df = df[
        [
            "sampling_reference",
            "water_parameter_code",
            "parameter_quality_class",
            "substituted_value",
            "uncompliant",
        ]
    ]

    print("3. Joining sample results with towns (code_insee)...")
    merged = df.merge(sample_towns, on="sampling_reference", how="inner")

    is_qual = merged["parameter_quality_class"].eq("O") | merged["water_parameter_code"].isin(
        QUALITATIVE_PARAMETERS
    )
    quant_df = merged[~is_qual].copy()
    qual_df = merged[is_qual].copy()

    parts = []
    if len(quant_df):
        quant_df["water_parameter_code"] = quant_df["water_parameter_code"].cat.remove_unused_categories()
        quant_agg = (
            quant_df.groupby(["code_insee", "water_parameter_code"], observed=True)
            .agg(
                mean=("substituted_value", "mean"),
                min=("substituted_value", "min"),
                max=("substituted_value", "max"),
                uncompliant_share=("uncompliant", "mean"),
            )
            .unstack("water_parameter_code")
        )
        quant_agg.columns = [f"{param}_{stat}" for stat, param in quant_agg.columns]
        parts.append(quant_agg)

    if len(qual_df):
        qual_df["water_parameter_code"] = qual_df["water_parameter_code"].cat.remove_unused_categories()
        qual_agg = (
            qual_df.groupby(["code_insee", "water_parameter_code"], observed=True)
            .agg(uncompliant_share=("uncompliant", "mean"))
            .unstack("water_parameter_code")
        )
        qual_agg.columns = [f"{param}_{stat}" for stat, param in qual_agg.columns]
        parts.append(qual_agg)

    town_df = pd.concat(parts, axis=1)
    town_df = town_df.sort_index(axis=0).sort_index(axis=1)
    town_df.index.name = "code_insee"
    town_df = town_df.dropna(axis=1, how="all")

    print(f"Done! Final town dataset shape: {town_df.shape[0]:,} towns x {town_df.shape[1]:,} columns.")

    if output_path is not None:
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        town_df.to_csv(output_path)
        print(f"Saved dataset to {output_path}")

    return town_df


if __name__ == "__main__":
    # Full 2025 dataset (use min_sample_coverage=0.20 for the 25 routine metrics, or 0.0 for all)
    df_towns = build_town_metrics_dataset(
        use_sample=False,
        min_sample_coverage=0.00,
        output_path=ROOT / "clustering" / "outputs" / "town_metrics_2025.csv",
    )
    print(df_towns.iloc[:5, :8])