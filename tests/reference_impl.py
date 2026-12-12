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


# ---------------------------------------------------------------------------
# Histogram references
# ---------------------------------------------------------------------------


def bt601_luminance_uint8(image: np.ndarray) -> np.ndarray:
    """BT.601 luminance quantised the same way as the histogram module.

    This is a separate implementation from ``bt601_luminance`` so the rounding
    used by the histogram code is checked independently.
    """
    if image.ndim == 2:
        return image.astype(np.uint8, copy=True)
    y = (
        0.299 * image[..., 0].astype(np.float64)
        + 0.587 * image[..., 1].astype(np.float64)
        + 0.114 * image[..., 2].astype(np.float64)
    )
    return np.clip(np.rint(y), 0, 255).astype(np.uint8)


def reference_equalization_lut(hist: np.ndarray) -> np.ndarray:
    """CDF-min equalisation LUT built with an explicit loop over occupied bins."""
    hist = np.asarray(hist, dtype=np.float64)
    cdf = np.cumsum(hist)
    occupied = [i for i, count in enumerate(hist) if count > 0]
    if not occupied:
        return np.arange(256, dtype=np.uint8)
    cdf_min = cdf[occupied[0]]
    denominator = cdf[-1] - cdf_min
    if denominator <= 0:
        return np.arange(256, dtype=np.uint8)
    lut = np.empty(256, dtype=np.uint8)
    for value in range(256):
        lut[value] = int(np.clip(np.rint((cdf[value] - cdf_min) * 255.0 / denominator), 0, 255))
    return lut


def reference_histogram_equalization(image: np.ndarray) -> np.ndarray:
    """Equalise the luminance of a 2-D grayscale image independently."""
    gray = bt601_luminance_uint8(image)
    hist = np.bincount(gray.ravel(), minlength=256).astype(np.float64)
    lut = reference_equalization_lut(hist)
    return lut[gray]


def reference_histogram_matching_lut(source: np.ndarray, reference: np.ndarray) -> np.ndarray:
    """Build the source-to-reference CDF lookup table with explicit loops."""
    source_y = bt601_luminance_uint8(source)
    reference_y = bt601_luminance_uint8(reference)
    source_hist = np.bincount(source_y.ravel(), minlength=256).astype(np.float64)
    reference_hist = np.bincount(reference_y.ravel(), minlength=256).astype(np.float64)
    source_cdf = np.cumsum(source_hist) / source_hist.sum()
    reference_cdf = np.cumsum(reference_hist) / reference_hist.sum()
    lut = np.empty(256, dtype=np.uint8)
    for value in range(256):
        target = 255
        for candidate in range(256):
            if reference_cdf[candidate] >= source_cdf[value]:
                target = candidate
                break
        lut[value] = target
    return lut


def reference_histogram_matching(source: np.ndarray, reference: np.ndarray) -> np.ndarray:
    """Match a 2-D grayscale source to a 2-D grayscale reference."""
    source_y = bt601_luminance_uint8(source)
    return reference_histogram_matching_lut(source, reference)[source_y]


# ---------------------------------------------------------------------------
# Linear convolution and smoothing references
# ---------------------------------------------------------------------------


def convolve2d_same(image: np.ndarray, kernel: np.ndarray, padding: str = "reflect") -> np.ndarray:
    """Naive 2-D 'same' convolution with explicit loops (grayscale or RGB)."""
    image = np.asarray(image, dtype=np.float64)
    kernel = np.asarray(kernel, dtype=np.float64)
    pad = kernel.shape[0] // 2

    def apply_channel(channel: np.ndarray) -> np.ndarray:
        padded = np.pad(channel, ((pad, pad), (pad, pad)), mode=padding)
        out = np.zeros_like(channel, dtype=np.float64)
        kh, kw = kernel.shape
        for y in range(channel.shape[0]):
            for x in range(channel.shape[1]):
                window = padded[y : y + kh, x : x + kw]
                out[y, x] = float(np.sum(window * kernel[::-1, ::-1]))
        return out

    if image.ndim == 2:
        return apply_channel(image)
    return np.stack([apply_channel(image[:, :, c]) for c in range(image.shape[2])], axis=2)


def _window_reduce(image: np.ndarray, kernel_size: int, padding: str, reducer) -> np.ndarray:
    pad = kernel_size // 2
    mode = "constant" if padding == "zero" else padding

    def apply_channel(channel: np.ndarray) -> np.ndarray:
        padded = np.pad(channel.astype(np.float64), ((pad, pad), (pad, pad)), mode=mode)
        out = np.zeros_like(channel, dtype=np.float64)
        for y in range(channel.shape[0]):
            for x in range(channel.shape[1]):
                out[y, x] = reducer(padded[y : y + kernel_size, x : x + kernel_size])
        return out

    if image.ndim == 2:
        result = apply_channel(image)
    else:
        result = np.stack([apply_channel(image[:, :, c]) for c in range(image.shape[2])], axis=2)
    return np.clip(np.rint(result), 0, 255).astype(np.uint8)


def reference_box_filter(image: np.ndarray, kernel_size: int = 3, padding: str = "reflect") -> np.ndarray:
    return _window_reduce(image, kernel_size, padding, np.mean)


def reference_median_filter(image: np.ndarray, kernel_size: int = 3, padding: str = "reflect") -> np.ndarray:
    return _window_reduce(image, kernel_size, padding, np.median)


def reference_min_filter(image: np.ndarray, kernel_size: int = 3, padding: str = "reflect") -> np.ndarray:
    return _window_reduce(image, kernel_size, padding, np.min)


def reference_max_filter(image: np.ndarray, kernel_size: int = 3, padding: str = "reflect") -> np.ndarray:
    return _window_reduce(image, kernel_size, padding, np.max)


def binomial_gaussian_kernel(kernel_size: int) -> np.ndarray:
    """Binomial approximation used by ``smoothing.GAUSSIAN_KERNELS``.

    The 1-D rows are [1,2,1], [1,4,6,4,1] and [1,6,15,20,15,6,1]; the 2-D kernel
    is their normalised outer product.
    """
    rows = {
        3: np.array([1, 2, 1], dtype=np.float64),
        5: np.array([1, 4, 6, 4, 1], dtype=np.float64),
        7: np.array([1, 6, 15, 20, 15, 6, 1], dtype=np.float64),
    }
    row = rows[kernel_size]
    return np.outer(row, row) / float(row.sum() ** 2)


def reference_gaussian_filter(image: np.ndarray, kernel_size: int = 3, padding: str = "reflect") -> np.ndarray:
    kernel = binomial_gaussian_kernel(kernel_size)
    mode = "constant" if padding == "zero" else padding
    result = convolve2d_same(image, kernel, mode)
    return np.clip(np.rint(result), 0, 255).astype(np.uint8)


# ---------------------------------------------------------------------------
# Sharpening references
# ---------------------------------------------------------------------------


def gaussian_kernel(kernel_size: int = 5, sigma: float = 1.0) -> np.ndarray:
    """Continuous Gaussian sampled on an odd grid and normalised."""
    radius = kernel_size // 2
    coords = np.arange(-radius, radius + 1, dtype=np.float64)
    x, y = np.meshgrid(coords, coords)
    kernel = np.exp(-(x ** 2 + y ** 2) / (2.0 * sigma ** 2))
    return kernel / kernel.sum()


def _truncate_to_uint8(values: np.ndarray) -> np.ndarray:
    return np.clip(np.floor(values), 0, 255).astype(np.uint8)


def reference_laplacian_sharpening(
    image: np.ndarray, alpha: float = 1.0, connectivity: int = 4
) -> np.ndarray:
    if connectivity == 4:
        kernel = np.array([[0, -1, 0], [-1, 4, -1], [0, -1, 0]], dtype=np.float64)
    elif connectivity == 8:
        kernel = np.array([[-1, -1, -1], [-1, 8, -1], [-1, -1, -1]], dtype=np.float64)
    else:
        raise ValueError("connectivity must be 4 or 8")
    laplacian = convolve2d_same(image, kernel, "reflect")
    return _truncate_to_uint8(image.astype(np.float64) + alpha * laplacian)


def reference_unsharp_masking(
    image: np.ndarray, amount: float = 1.0, kernel_size: int = 5, sigma: float = 1.0
) -> np.ndarray:
    kernel = gaussian_kernel(kernel_size, sigma)
    blurred = convolve2d_same(image, kernel, "reflect")
    sharpened = image.astype(np.float64) + amount * (image.astype(np.float64) - blurred)
    return _truncate_to_uint8(sharpened)


def reference_high_boost(
    image: np.ndarray, boost: float = 1.5, kernel_size: int = 5, sigma: float = 1.0
) -> np.ndarray:
    kernel = gaussian_kernel(kernel_size, sigma)
    blurred = convolve2d_same(image, kernel, "reflect")
    return _truncate_to_uint8(boost * image.astype(np.float64) - blurred)


def reference_gradient_sharpen(
    image: np.ndarray, kx: np.ndarray, ky: np.ndarray, strength: float = 1.0
) -> np.ndarray:
    gx = convolve2d_same(image, np.asarray(kx, dtype=np.float64), "reflect")
    gy = convolve2d_same(image, np.asarray(ky, dtype=np.float64), "reflect")
    magnitude = np.sqrt(gx ** 2 + gy ** 2)
    return _truncate_to_uint8(image.astype(np.float64) + strength * magnitude)


SOBEL_X = np.array([[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]], dtype=np.float64)
SOBEL_Y = np.array([[-1, -2, -1], [0, 0, 0], [1, 2, 1]], dtype=np.float64)
PREWITT_X = np.array([[-1, 0, 1], [-1, 0, 1], [-1, 0, 1]], dtype=np.float64)
PREWITT_Y = np.array([[-1, -1, -1], [0, 0, 0], [1, 1, 1]], dtype=np.float64)
