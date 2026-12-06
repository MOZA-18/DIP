"""Independent reference implementations used only by the test suite.

These deliberately use simple loops / textbook formulas so that the vectorised
production code is verified against a second, independent implementation.
They are not imported by the application.
"""

from __future__ import annotations

import numpy as np


def bt601_luminance(image: np.ndarray) -> np.ndarray:
    """ITU-R BT.601 luma: Y = 0.299 R + 0.587 G + 0.114 B."""
    if image.ndim == 2:
        return image.astype(np.float64)
    return (
        0.299 * image[..., 0].astype(np.float64)
        + 0.587 * image[..., 1].astype(np.float64)
        + 0.114 * image[..., 2].astype(np.float64)
    )


def brute_force_otsu_threshold(image: np.ndarray) -> int:
    """Textbook Otsu search over all 256 thresholds (grayscale input)."""
    hist = np.bincount(image.ravel(), minlength=256).astype(np.float64)
    total = hist.sum()
    if total == 0:
        return 0
    probs = hist / total

    best_threshold = 0
    best_variance = -1.0
    for t in range(256):
        w0 = probs[: t + 1].sum()
        w1 = 1.0 - w0
        if w0 <= 0.0 or w1 <= 0.0:
            variance = 0.0
        else:
            mu0 = (np.arange(t + 1) * probs[: t + 1]).sum() / w0
            mu1 = (np.arange(t + 1, 256) * probs[t + 1 :]).sum() / w1
            variance = w0 * w1 * (mu0 - mu1) ** 2
        if variance > best_variance:
            best_variance = variance
            best_threshold = t
    return best_threshold


def naive_adaptive_threshold(
    image: np.ndarray, block_size: int = 11, c: float = 2.0
) -> np.ndarray:
    """Local-mean thresholding with explicit loops and edge-replicated padding."""
    lum = image.astype(np.float64)
    pad = block_size // 2
    padded = np.pad(lum, pad, mode="edge")
    height, width = lum.shape
    result = np.zeros((height, width), dtype=np.uint8)
    for y in range(height):
        for x in range(width):
            window = padded[y : y + block_size, x : x + block_size]
            threshold = window.mean() - float(c)
            result[y, x] = 255 if lum[y, x] > threshold else 0
    return result


def piecewise_contrast_stretch(
    image: np.ndarray, r1: float, r2: float, s1: float, s2: float
) -> np.ndarray:
    """Textbook piecewise-linear contrast stretch on a 2-D array."""
    values = image.astype(np.float64)
    result = np.empty_like(values)
    result[values <= r1] = (s1 / r1) * values[values <= r1] if r1 > 0 else s1
    middle = (values > r1) & (values <= r2)
    result[middle] = s1 + ((s2 - s1) / (r2 - r1)) * (values[middle] - r1)
    upper = values > r2
    result[upper] = (
        s2 + ((255 - s2) / (255 - r2)) * (values[upper] - r2) if r2 < 255 else s2
    )
    return result
