import numpy as np
from scipy.special import expit


class Linear:
    def __init__(self, logistic=False):
        self.logistic = logistic

    def fit(self, x, y, steps=500):
        a = np.c_[np.ones(len(x)), x]
        if np.shape(y) != (len(a),):
            raise ValueError("expected vector")
        self.w = np.zeros(a.shape[1])
        for _ in range(steps):
            self.w -= 0.1 * a.T @ (self.predict(x) - y) / len(a)
        return self

    def predict(self, x):
        z = self.w[0] + np.asarray(x) @ self.w[1:]
        return expit(z) if self.logistic else z


class Neighbors:
    def fit(self, x, y):
        self.x, self.y = np.asarray(x), np.asarray(y)
        return self

    def predict(self, x, k=3):
        return [
            np.bincount(self.y[np.argsort(((self.x - v) ** 2).sum(1), kind="stable")[:k]]).argmax()
            for v in x
        ]


class Bayes:
    def fit(self, x, y):
        self.labels = np.unique(y)
        self.groups = [x[y == i] for i in self.labels]
        return self

    def predict(self, x):
        scores = []
        for a in self.groups:
            var = a.var(0) + 1e-9
            scores.append(np.log(len(a)) - 0.5 * (np.log(var) + (x - a.mean(0)) ** 2 / var).sum(1))
        return self.labels[np.argmax(scores, axis=0)]


class Tree:
    def fit(self, x, y, depth=3):
        self.label = np.bincount(y).argmax()
        self.branch = None
        best = np.inf
        if depth and len(np.unique(y)) > 1:
            for j in range(x.shape[1]):
                for t in np.unique(x[:, j])[1:]:
                    left = x[:, j] < t
                    loss = sum(
                        len(a) * (1 - ((np.bincount(a) / len(a)) ** 2).sum())
                        for a in (y[left], y[~left])
                    )
                    if loss < best:
                        best, self.branch = loss, (j, t)
            if self.branch:
                j, t = self.branch
                left = x[:, j] < t
                self.children = [Tree().fit(x[m], y[m], depth - 1) for m in (left, ~left)]
        return self

    def one(self, v):
        if not self.branch:
            return self.label
        j, t = self.branch
        return self.children[int(v[j] >= t)].one(v)

    def predict(self, x):
        return [self.one(v) for v in x]
