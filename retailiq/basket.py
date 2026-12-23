import pandas as pd
from mlxtend.frequent_patterns import apriori, fpgrowth


def basket(x, minimum=0.02, algorithm="fp"):
    if x.sku.nunique() > 300 or x.order.nunique() > 100000:
        raise ValueError("basket budget exceeded")
    matrix = pd.crosstab(x.order, x.sku) > 0
    freq = (fpgrowth if algorithm == "fp" else apriori)(
        matrix, min_support=minimum, use_colnames=True, max_len=2
    )
    support = dict(zip(freq.itemsets, freq.support))
    rules = []
    for pair, p in support.items():
        if len(pair) != 2:
            continue
        for a, b in [sorted(pair), sorted(pair, reverse=True)]:
            c = p / support[frozenset([a])]
            prior = support[frozenset([b])]
            rules.append(
                dict(
                    source=str(a),
                    target=str(b),
                    count=round(p * len(matrix)),
                    support=p,
                    confidence=c,
                    lift=c / prior,
                    conviction=(1 - prior) / (1 - c) if c < 1 else None,
                )
            )
    return dict(
        orders=len(matrix),
        rules=sorted(rules, key=lambda r: (-r["lift"], r["source"], r["target"]))[:100],
    )
