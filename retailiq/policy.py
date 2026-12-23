import numpy as np


def simulate(seed=42):
    results = {}
    for method in ["random", "fixed", "epsilon", "ucb"]:
        rewards = []
        regrets = []
        for episode in range(12):
            rng = np.random.default_rng(seed + episode)
            means = rng.uniform(0.1, 0.9, 4)
            outcomes = rng.random((300, 4)) < means
            n = np.zeros(4)
            total = np.zeros(4)
            regret = 0.0
            for i, row in enumerate(outcomes):
                avg = total / np.maximum(n, 1)
                if method == "random" or (method == "epsilon" and rng.random() < 0.1):
                    action = int(rng.integers(4))
                elif method == "fixed":
                    action = 0
                elif method == "ucb":
                    action = (avg + np.sqrt(2 * np.log(i + 2) / (n + 1e-6))).argmax()
                else:
                    action = avg.argmax()
                total[action] += row[action]
                n[action] += 1
                regret += means.max() - means[action]
            rewards.append(total.sum())
            regrets.append(regret)
        results[method] = dict(reward=np.mean(rewards), sd=np.std(rewards), regret=np.mean(regrets))
    return dict(synthetic=True, episodes=12, steps=300, policies=results)
