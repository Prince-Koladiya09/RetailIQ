import numpy as np
from PIL import Image

from .data import digest


def decode(root, name, license):
    p = (root / name).resolve()
    if not license or p.parent != root.resolve() or p.stat().st_size > 2_000_000:
        raise ValueError("invalid image source")
    with Image.open(p) as image:
        if image.format not in ("JPEG", "PNG") or max(image.size) > 2048:
            raise ValueError("unsupported image")
        return np.asarray(image.convert("RGB").resize((16, 16))), digest(p.read_bytes())


def swatches(seed=42):
    r = np.random.default_rng(seed)
    labels = np.repeat(np.arange(3), 30)
    images = np.clip(
        180 * np.eye(3)[labels, None, None, :] + r.normal(35, 20, (90, 16, 16, 3)), 0, 255
    )
    return images, labels, np.arange(90) // 3
