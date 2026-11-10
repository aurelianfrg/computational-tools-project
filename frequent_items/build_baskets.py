"""
Frequent items on water quality data: building baskets.

Basket = one sample (sampling_reference).
Item   = one abnormality in the sample, e.g. ECOLI_LIM_HIGH, PH_REF_LOW, ASP_ABNORMAL.


"""
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from preprocessing.water_quality_loading import load_plv, load_result  # noqa: E402

OUTPUT_PATH = ROOT / "frequent_items" / "outputs" / "baskets.json"

# Columns needed to build items (translated names).
COLUMNS = [
    "sampling_reference",       # sample ID = basket ID
    "water_parameter_code",     # ECOLI, NO3, PH... = beginning of the item name
    "parameter_quality_class",  # N = numeric, O = qualitative
    "numeric_value",            # result as a number (0 = not detected, 1 = "anormal" for O)
    "reference_unit",           # unit of the result, to check consistency with the limit
    "quality_limit",            # legal limit, e.g. "<=0,1 µg/L"
    "quality_reference_value",  # reference value, e.g. ">=6,5 et <=9 unité pH"
]

# Limits that are not a concentration in water, so a result cannot be compared with them.
NON_COMPARABLE_LIMITS = ["POIDS CORPOREL"]

QUALITATIVE_PARAMETERS = ["ASP", "ODQ", "SAVQ"]


_NUM = r"(-?\d+(?:[.,]\d+)?)"
_LO_RE = re.compile(r">=?\s*" + _NUM)
_HI_RE = re.compile(r"<=?\s*" + _NUM)


def load_filtered_results(keep_qualitative=True):
    """Loads RESULT with the needed columns and removes rows without limits.

    A row is kept if it has a legal limit or a reference value. With
    keep_qualitative=True, verified qualitative parameters from
    QUALITATIVE_PARAMETERS (appearance, odour, taste) are kept as well: they
    have no limits, but an "anormal" result is also an abnormality.
    Rows without a numeric value (cannot be compared) and without a parameter
    code (no item name can be built) are removed too.
    """
    df = load_result(columns=COLUMNS)
    n_all = len(df)

    keep = df["quality_limit"].notna() | df["quality_reference_value"].notna()
    if keep_qualitative:
        keep |= df["water_parameter_code"].isin(QUALITATIVE_PARAMETERS)

    # Check: qualitative parameters without limits that are skipped (not verified).
    skipped = df[~keep & df["parameter_quality_class"].eq("O")]
    if len(skipped):
        print("Skipped qualitative parameters without limits (not in QUALITATIVE_PARAMETERS):")
        print(skipped["water_parameter_code"].value_counts().loc[lambda s: s > 0]
              .head(15).to_string())

    no_value = keep & df["numeric_value"].isna()
    no_code = keep & df["water_parameter_code"].isna()
    print(f"Removed rows with a limit but no value: {no_value.sum():,}, "
          f"without a parameter code: {no_code.sum():,}")
    keep &= ~no_value & ~no_code

    df = df[keep].reset_index(drop=True)
    print(f"Loaded {n_all:,} rows, after filtering {len(df):,} remain "
          f"({len(df) / n_all:.1%})")
    return df


def parse_bounds(text):
    """Converts limit text into (lower_bound, upper_bound).

    '<=0,1 µg/L'            -> (nan, 0.1)
    '>=6,5 et <=9 unité pH' -> (6.5, 9.0)
    """
    if any(p in text for p in NON_COMPARABLE_LIMITS):
        return float("nan"), float("nan")

    def to_float(match):
        return float(match.group(1).replace(",", ".")) if match else float("nan")

    return to_float(_LO_RE.search(text)), to_float(_HI_RE.search(text))


def parse_limits(df):
    """Adds bound columns to df: lim_lo, lim_hi, ref_lo, ref_hi.

    NaN = the bound does not exist. Returns a dict {column: table text -> (lo, hi)}
    to check the parsing.
    """
    tables = {}
    for col, prefix in [("quality_limit", "lim"), ("quality_reference_value", "ref")]:
        categories = df[col].cat.categories
        table = pd.DataFrame(
            [parse_bounds(c) for c in categories],
            index=categories,
            columns=["lo", "hi"],
        )
        df[f"{prefix}_lo"] = df[col].map(table["lo"]).astype(float)
        df[f"{prefix}_hi"] = df[col].map(table["hi"]).astype(float)
        tables[col] = table
    return tables



def make_items(df):
    """Turns exceedances into items. Returns a frame (sampling_reference, item)
    only for rows that produced an item.

    One row produces at most one item. Order of conditions = priority:
    qualitative "anormal" result (only QUALITATIVE_PARAMETERS and value 1;
    2 = "Non mesuré" is not an abnormality), then legal limit,
    then reference value.
    Comparison with NaN gives False, so missing bounds are skipped.
    """
    v = df["numeric_value"]
    qualitative = df["water_parameter_code"].isin(QUALITATIVE_PARAMETERS).to_numpy()

    conditions = [
        qualitative & (v == 1).to_numpy(),
        (v > df["lim_hi"]).to_numpy(),
        (v < df["lim_lo"]).to_numpy(),
        (v > df["ref_hi"]).to_numpy(),
        (v < df["ref_lo"]).to_numpy(),
    ]
    suffixes = ["_ABNORMAL", "_LIM_HIGH", "_LIM_LOW", "_REF_HIGH", "_REF_LOW"]
    suffix = np.select(conditions, suffixes, default="")

    has_item = suffix != ""
    codes = pd.Series(df.loc[has_item, "water_parameter_code"].astype(str).to_numpy())
    items = pd.DataFrame({
        "sampling_reference": df.loc[has_item, "sampling_reference"].to_numpy(),
        "item": codes + pd.Series(suffix[has_item]),
    })
    return items



def build_baskets(items):
    """Groups items by sample. Returns a Series: sampling_reference -> list of items.

    set removes duplicates (the same parameter measured twice in one sample).
    """
    return items.groupby("sampling_reference")["item"].agg(lambda s: sorted(set(s)))


def count_all_samples():
    """Number of all samples in PLV, used to rescale support to all samples."""
    plv = load_plv(columns=["sampling_reference"])
    return int(plv["sampling_reference"].nunique())


def save_baskets(baskets, n_samples_total, path=OUTPUT_PATH):
    path.parent.mkdir(parents=True, exist_ok=True)
    data = {
        "n_samples_total": n_samples_total,
        "n_baskets": len(baskets),
        "baskets": baskets.to_dict(),
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)
    print(f"\nSaved {len(baskets):,} baskets to {path}")


def load_baskets(path=OUTPUT_PATH):
    """Loads saved baskets. Returns (dict id -> list of items, number of all samples)."""
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return data["baskets"], data["n_samples_total"]


if __name__ == "__main__":
    df = load_filtered_results()
    tables = parse_limits(df)
    for col, table in tables.items():
        unparsed = table[table["lo"].isna() & table["hi"].isna()]
        if len(unparsed):
            print(f"{col}: limits without bounds (skipped): {list(unparsed.index)}")

    items = make_items(df)
    baskets = build_baskets(items)
    n_total = count_all_samples()

    sizes = baskets.str.len()
    print(f"\nAll samples (PLV):               {n_total:,}")
    print(f"Baskets (samples with items):    {len(baskets):,} ({len(baskets) / n_total:.1%})")
    print(f"Baskets with at least 2 items:   {(sizes >= 2).sum():,}")
    print("\nBasket size distribution:")
    print(sizes.value_counts().sort_index().head(10).to_string())
    print("\nMost frequent items:")
    print(items["item"].value_counts().head(20).to_string())
    print("\nExample baskets:")
    print(baskets[sizes >= 2].head(10).to_string())

    save_baskets(baskets, n_total)