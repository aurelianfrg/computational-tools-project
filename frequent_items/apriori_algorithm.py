"""
Frequent items: Apriori and association rules on baskets from build_baskets.py.

"""
import inspect
import sys
from pathlib import Path

import pandas as pd
from mlxtend.frequent_patterns import apriori, association_rules
from mlxtend.preprocessing import TransactionEncoder

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from frequent_items.build_baskets import OUTPUT_PATH, load_baskets  # noqa: E402

OUTPUT_DIR = OUTPUT_PATH.parent


# An itemset is "frequent" if it occurs in at least MIN_SUPPORT of the baskets.
MIN_SUPPORT = 0.005
# A rule is kept if the right-hand side occurs in at least this share of
# baskets that contain the left-hand side.
MIN_CONFIDENCE = 0.3



def to_onehot(baskets):
    """List of baskets -> True/False frame: row = basket, column = item."""
    te = TransactionEncoder()
    matrix = te.fit_transform(baskets)
    return pd.DataFrame(matrix, columns=te.columns_)


def find_frequent_itemsets(onehot, n_samples_total, min_support=MIN_SUPPORT):
    """Runs Apriori. Returns a frame with columns:

        itemsets     - set of items (frozenset)
        length       - number of items in the set
        count        - number of baskets containing the set
        support      - share of baskets (samples with a problem)
        support_all  - share of all samples in PLV
    """

    itemsets = apriori(onehot, min_support=min_support, use_colnames=True)
    n_baskets = len(onehot)
    itemsets["length"] = itemsets["itemsets"].apply(len)
    itemsets["count"] = (itemsets["support"] * n_baskets).round().astype(int)
    itemsets["support_all"] = itemsets["count"] / n_samples_total
    return itemsets.sort_values("support", ascending=False).reset_index(drop=True)


def find_rules(itemsets, n_baskets, min_confidence=MIN_CONFIDENCE):
    """Builds rules X -> Y from frequent itemsets. Returns a frame with columns:

        antecedents, consequents - left (X) and right (Y) side of the rule
        support                  - how often X and Y occur together
        confidence               - P(Y | X)
        lift                     - confidence / support(Y); > 1 = association
    """
    kwargs = dict(metric="confidence", min_threshold=min_confidence)
    # Newer mlxtend versions require the number of baskets (num_itemsets).
    if "num_itemsets" in inspect.signature(association_rules).parameters:
        kwargs["num_itemsets"] = n_baskets

    rules = association_rules(itemsets[["support", "itemsets"]], **kwargs)
    columns = ["antecedents", "consequents", "antecedent support",
               "consequent support", "support", "confidence", "lift"]
    return rules[columns].sort_values("lift", ascending=False).reset_index(drop=True)


#helpers to make the output more readable
def _fmt(itemset):
    return ", ".join(sorted(itemset))


def readable(df, set_columns):
    out = df.copy()
    for col in set_columns:
        out[col] = out[col].apply(_fmt)
    return out


if __name__ == "__main__":
    baskets_dict, n_total = load_baskets()
    baskets = list(baskets_dict.values())
    print(f"Baskets: {len(baskets):,}, all samples: {n_total:,}")

    onehot = to_onehot(baskets)
    print(f"Distinct items: {onehot.shape[1]}")

    itemsets = find_frequent_itemsets(onehot, n_total)
    print(f"\nFrequent itemsets (min_support={MIN_SUPPORT}): {len(itemsets)}")
    print(itemsets["length"].value_counts().sort_index().to_string())

    pd.set_option("display.max_colwidth", None)
    pd.set_option("display.width", 200)

    multi = itemsets[itemsets["length"] >= 2]
    print("\nMost frequent itemsets with at least 2 items:")
    print(readable(multi, ["itemsets"]).head(20).to_string(index=False))

    rules = find_rules(itemsets, len(onehot))
    print(f"\nRules (min_confidence={MIN_CONFIDENCE}): {len(rules)}")
    print("\nRules with the highest lift:")
    print(readable(rules, ["antecedents", "consequents"])
          [["antecedents", "consequents", "support", "confidence", "lift"]]
          .head(20).round(3).to_string(index=False))

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    readable(itemsets, ["itemsets"]).to_csv(OUTPUT_DIR / "frequent_itemsets.csv", index=False)
    readable(rules, ["antecedents", "consequents"]).to_csv(
        OUTPUT_DIR / "association_rules.csv", index=False)
    print(f"\nSaved frequent_itemsets.csv and association_rules.csv to {OUTPUT_DIR}")