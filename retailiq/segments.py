import numpy as np
from sklearn.cluster import DBSCAN, AgglomerativeClustering, KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.preprocessing import StandardScaler

from .features import DAY, rfm


def segments(x):
    a = rfm(x, x.time.max() + DAY).head(2000)
    z = StandardScaler().fit_transform(a)
    results = {}
    for name, model in [
        ("kmeans", KMeans(3, random_state=42, n_init=10)),
        ("hierarchy", AgglomerativeClustering(3)),
        ("density", DBSCAN()),
    ]:
        labels = model.fit_predict(z)
        valid = labels != -1
        k = len(set(labels[valid]))
        results[name] = dict(
            noise=int(sum(~valid)),
            silhouette=silhouette_score(z[valid], labels[valid]) if 1 < k < valid.sum() else None,
            profiles=a.groupby(labels).mean().reset_index().to_dict("records"),
            sizes=np.unique(labels, return_counts=True)[1].tolist(),
        )
        if name == "kmeans":
            results[name]["stability"] = adjusted_rand_score(
                labels, KMeans(3, random_state=7, n_init=10).fit_predict(z)
            )
    return dict(models=results, projection=PCA(2).fit_transform(z).tolist())


class Projection:
    def fit(self, x):
        self.mean = x.mean(0)
        self.axes = np.linalg.svd(x - self.mean, full_matrices=False)[2]
        return self

    def transform(self, x, k=2):
        return (x - self.mean) @ self.axes[:k].T


def cluster(x, k, seed=42):
    centers = x[np.random.default_rng(seed).choice(len(x), k, replace=False)]
    for _ in range(100):
        ids = ((x[:, None] - centers) ** 2).sum(2).argmin(1)
        new = np.array([x[ids == i].mean(0) if i in ids else c for i, c in enumerate(centers)])
        if np.allclose(new, centers):
            break
        centers = new
    return ids
