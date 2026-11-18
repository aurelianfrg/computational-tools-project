"""
This code runs the apriori algorithm on the baskets built in buildbaskets.py and returns the frequent itemsets with association rules

"""
import inspect
import sys
from pathlib import Path

import pandas as pd
from mlxtend.frequent_patterns import apriori, association_rules
from mlxtend.preprocessing import TransactionEncoder

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from frequent_items.build_baskets import OUTPUT_PATH, load_baskets  

OUTPUT_DIR = OUTPUT_PATH.parent



MIN_SUPPORT = 0.005
MIN_CONFIDENCE = 0.3



def to_onehot(baskets):
    te = TransactionEncoder()
    matrix = te.fit_transform(baskets)
    return pd.DataFrame(matrix, columns=te.columns_)


def find_frequent_itemsets(onehot, n_samples_total, min_support=MIN_SUPPORT):
    """Runs Apriori from the package """

    itemsets = apriori(onehot, min_support=min_support, use_colnames=True)
    n_baskets = len(onehot)
    itemsets["length"] = itemsets["itemsets"].apply(len)
    itemsets["count"] = (itemsets["support"] * n_baskets).round().astype(int)
    itemsets["support_all"] = itemsets["count"] / n_samples_total
    return itemsets.sort_values("support", ascending=False).reset_index(drop=True)


def find_rules(itemsets, n_baskets, min_confidence=MIN_CONFIDENCE):
    """Builds rules X -> Y from frequent itemsets, sorted by lift."""
    rules = association_rules(itemsets[["support", "itemsets"]],
                              num_itemsets=n_baskets,
                              metric="confidence", min_threshold=min_confidence)
    columns = ["antecedents", "consequents", "antecedent support",
               "consequent support", "support", "confidence", "lift"]
    return rules[columns].sort_values("lift", ascending=False, ignore_index=True)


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