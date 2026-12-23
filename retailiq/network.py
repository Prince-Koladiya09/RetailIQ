import numpy as np


class Network:
    def __init__(self, width, seed=42):
        rng = np.random.default_rng(seed)
        self.w = rng.normal(0, 0.2, (width + 1, 8))
        self.v = rng.normal(0, 0.2, 8)

    def predict(self, x):
        return np.tanh(np.c_[x, np.ones(len(x))] @ self.w) @ self.v

    def gradients(self, x, y):
        a = np.c_[x, np.ones(len(x))]
        h = np.tanh(a @ self.w)
        e = 2 * (h @ self.v - y) / len(x)
        return a.T @ ((e[:, None] * self.v) * (1 - h * h)), h.T @ e

    def fit(self, x, y):
        for _ in range(300):
            dw, dv = self.gradients(x, y)
            self.w -= 0.05 * dw
            self.v -= 0.05 * dv
        return self
