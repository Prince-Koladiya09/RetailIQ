from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.model_selection import GroupShuffleSplit


def vision(images, labels, groups):
    z = images.reshape(len(images), 4, 4, 4, 4, 3).mean((2, 4)).reshape(len(images), -1) / 255
    a, b = next(GroupShuffleSplit(n_splits=1, random_state=42).split(z, groups=groups))
    model = LogisticRegression().fit(z[a], labels[a])
    ids = cosine_similarity(z[b], z[a]).argsort(axis=1)[:, -3:]
    return dict(
        macro_f1=f1_score(labels[b], model.predict(z[b]), average="macro"),
        hit_at_3=(labels[a][ids] == labels[b, None]).any(1).mean(),
        samples=len(b),
        encoder="4 by 4 RGB block means",
        nearest=a[ids].tolist(),
    ), (model, z[a], labels[a])
