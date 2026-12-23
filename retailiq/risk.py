import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.metrics import average_precision_score
from sklearn.neighbors import LocalOutlierFactor
from sklearn.preprocessing import RobustScaler
from sklearn.svm import OneClassSVM


def anomalies(x, truth=None):
    ref = x[x.time < x.time.quantile(0.75)].tail(5000)
    check = x[x.time >= x.time.quantile(0.75)].head(2000)
    cols = ["qty", "price", "sales"]
    scale = RobustScaler().fit(ref[cols])
    a, b = scale.transform(ref[cols]), scale.transform(check[cols])
    result = {}
    for name, model in [
        ("isolation", IsolationForest(random_state=42)),
        ("lof", LocalOutlierFactor(novelty=True)),
        ("svm", OneClassSVM(nu=0.02)),
        ("iqr", None),
    ]:
        if model is not None:
            model.fit(a)
            train, score = -model.score_samples(a), -model.score_samples(b)
        else:
            train, score = np.abs(a).max(1), np.abs(b).max(1)
        limit = np.quantile(train, 0.99)
        alerts = [
            dict(
                line=str(check.iloc[j].line),
                score=float(score[j]),
                signal=cols[np.abs(b[j]).argmax()],
            )
            for j in np.argsort(-score)[:20]
            if score[j] > limit
        ]
        result[name] = dict(threshold=limit, alerts=alerts)
        if truth is not None:
            y = truth.set_index("line").loc[check.line, "anomaly"]
            if y.nunique() == 2:
                result[name]["synthetic_ap"] = average_precision_score(y, score)
    return dict(
        detectors=result,
        meaning="Higher scores indicate unusual lines. Requires review. Fraud labels unavailable.",
    )
