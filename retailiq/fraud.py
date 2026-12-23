import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score


def fraud(path, delay_seconds=86400, budget=50):
    df = pd.read_csv(
        path, usecols=["TransactionID", "TransactionDT", "TransactionAmt", "isFraud"]
    ).sort_values("TransactionDT")
    return evaluate(df, delay_seconds, budget)


def evaluate(df, delay_seconds=86400, budget=50):
    if df.TransactionID.duplicated().any() or delay_seconds < 0 or budget < 1:
        raise ValueError("invalid benchmark")
    cut = df.TransactionDT.quantile(0.8)
    train = df[df.TransactionDT + delay_seconds < cut]
    test = df[df.TransactionDT >= cut]
    result = {}
    for group in [train, test]:
        if set(group.isFraud) != {0, 1}:
            raise ValueError("need both labels")
    for name, model in [
        ("logistic", LogisticRegression()),
        (
            "forest",
            RandomForestClassifier(
                n_estimators=30, max_depth=10, random_state=42, class_weight="balanced"
            ),
        ),
    ]:
        model.fit(train[["TransactionAmt"]], train.isFraud)
        p = model.predict_proba(test[["TransactionAmt"]])[:, 1]
        result[name] = dict(
            ap=average_precision_score(test.isFraud, p),
            precision=test.isFraud.iloc[p.argsort()[-budget:]].mean(),
        )
    priorities = test.assign(score=p).nlargest(budget, "score")
    return dict(
        prevalence=test.isFraud.mean(),
        delay=delay_seconds,
        models=result,
        alerts=priorities[["TransactionID", "TransactionAmt", "score", "isFraud"]].to_dict(
            "records"
        ),
        samples=len(test),
    )
