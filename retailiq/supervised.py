import numpy as np
from sklearn import metrics as m
from sklearn.calibration import calibration_curve
from sklearn.dummy import DummyClassifier, DummyRegressor
from sklearn.ensemble import (
    GradientBoostingClassifier,
    GradientBoostingRegressor,
    RandomForestClassifier,
    RandomForestRegressor,
)
from sklearn.feature_selection import SelectKBest, f_classif, f_regression
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

from .features import DAY, SCHEMA, fingerprint, rfm, splits


def train(x, task: str, seed=42):
    churn = task == "churn"
    h = {"churn": 60, "sales": 30, "clv": 180}[task]
    trainset, val, test = splits(x, h, churn)
    candidates = (
        {
            "baseline": DummyClassifier(strategy="prior"),
            "logistic": LogisticRegression(),
            "neighbors": KNeighborsClassifier(),
            "bayes": GaussianNB(),
            "svm": SVC(probability=True, random_state=seed),
            "forest": RandomForestClassifier(n_estimators=40, random_state=seed),
            "boost": GradientBoostingClassifier(random_state=seed),
        }
        if churn
        else {
            "baseline": DummyRegressor(strategy="median"),
            "ridge": Ridge(),
            "forest": RandomForestRegressor(n_estimators=40, random_state=seed),
            "boost": GradientBoostingRegressor(random_state=seed),
        }
    )
    models = {}
    for strength in (0.1, 10.0):
        candidates[f"linear {strength}"] = (
            LogisticRegression(C=strength) if churn else Ridge(alpha=strength)
        )

    def predict(model, a):
        return model.predict_proba(a[SCHEMA])[:, 1] if churn else model.predict(a[SCHEMA])

    def score(y, p):
        return float(m.average_precision_score(y, p) if churn else m.mean_absolute_error(y, p))

    scores = {}
    for name, est in candidates.items():
        selector = SelectKBest(
            f_classif if churn else f_regression, k=3 if name.startswith("linear ") else "all"
        )
        model = make_pipeline(selector, StandardScaler(), est).fit(trainset[SCHEMA], trainset.label)
        scores[name] = score(val.label, predict(model, val))
        models[name] = model
    winner = (max if churn else min)(scores, key=lambda k: scores[k])
    model = models[winner]
    y = test.label
    p = predict(model, test)
    details = {}
    if churn:
        v = predict(model, val)
        threshold = max(np.linspace(0.05, 0.95, 19), key=lambda t: m.f1_score(val.label, v >= t))
        details = dict(
            threshold=threshold,
            brier=m.brier_score_loss(y, p),
            precision=m.precision_score(y, p >= threshold, zero_division=0),
            recall=m.recall_score(y, p >= threshold),
            confusion=m.confusion_matrix(y, p >= threshold).tolist(),
            calibration=[a.tolist() for a in calibration_curve(y, p, n_bins=5)],
        )
    else:
        details = dict(
            residual_quantiles=np.quantile(y - p, [0.05, 0.5, 0.95]).tolist(),
            rmse=m.root_mean_squared_error(y, p),
        )
    current = rfm(x, x.time.max().floor("D") + DAY)
    imp = permutation_importance(
        model,
        val[SCHEMA],
        val.label,
        scoring="average_precision" if churn else "neg_mean_absolute_error",
        n_repeats=4,
        random_state=seed,
    )
    return dict(
        parameters={
            k: {
                n: v
                for n, v in est.get_params().items()
                if n
                in (
                    "alpha",
                    "C",
                    "n_estimators",
                    "n_neighbors",
                    "strategy",
                    "kernel",
                    "max_depth",
                    "var_smoothing",
                )
            }
            for k, est in candidates.items()
        },
        importance=dict(zip(SCHEMA, imp.importances_mean.tolist())),
        selected=model[0].get_feature_names_out().tolist(),
        validation_start=str(val.cut.min()),
        training_rows=len(trainset),
        winner=winner,
        metric="average precision" if churn else "MAE",
        validation=scores,
        test=score(y, p),
        baseline=score(y, predict(models["baseline"], test)),
        details=details,
        horizon=h,
        units="inactivity probability" if churn else "merchandise spend",
        split=fingerprint((trainset, val, test)),
        test_start=str(test.cut.min()),
        samples=len(test),
        predictions=dict(zip(map(str, current.index), predict(model, current).tolist())),
    ), model
