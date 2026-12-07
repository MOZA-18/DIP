"""NumPy implementations of histogram based image enhancement.

RGB operations use a floating point YCrCb conversion and transform only Y.
Equalization maps the first occupied intensity to zero using the CDF-min
formula. CLAHE's ``tile_grid_size`` is (tile rows, tile columns), and its
``clip_limit`` is a multiplier of the average tile-bin count.
"""

import numpy as np


def _validate_image(image: np.ndarray, name: str = "image") -> None:
    if not isinstance(image, np.ndarray):
        raise ValueError(f"{name} must be a NumPy array")
    if image.dtype != np.uint8:
        raise ValueError(f"{name} must have dtype uint8")
    if image.ndim == 2:
        height, width = image.shape
    elif image.ndim == 3 and image.shape[2] == 3:
        height, width = image.shape[:2]
    else:
        raise ValueError(f"{name} must have shape (H, W) or (H, W, 3)")
    if height == 0 or width == 0:
        raise ValueError(f"{name} must not be empty")


def _to_luminance(image: np.ndarray) -> np.ndarray:
    if image.ndim == 2:
        return image
    rgb = image.astype(np.float64)
    return np.clip(np.rint(0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]), 0, 255).astype(np.uint8)


def _replace_luminance(image: np.ndarray, new_y: np.ndarray) -> np.ndarray:
    if image.ndim == 2:
        return np.clip(new_y, 0, 255).astype(np.uint8)
    rgb = image.astype(np.float64)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    y = 0.299 * r + 0.587 * g + 0.114 * b
    cr = (r - y) * 0.713 + 128.0
    cb = (b - y) * 0.564 + 128.0
    y = np.asarray(new_y, dtype=np.float64)
    rr = y + 1.403 * (cr - 128.0)
    bb = y + 1.773 * (cb - 128.0)
    gg = (y - 0.299 * rr - 0.114 * bb) / 0.587
    return np.clip(np.rint(np.stack((rr, gg, bb), axis=-1)), 0, 255).astype(np.uint8)


def _compute_histogram(gray: np.ndarray) -> np.ndarray:
    return np.bincount(gray.ravel(), minlength=256).astype(np.int64, copy=False)


def compute_histogram(image: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Return raw 256-bin counts and normalized CDF (RGB uses luminance)."""
    _validate_image(image)
    gray = _to_luminance(image)
    hist = _compute_histogram(gray)
    return hist, np.cumsum(hist, dtype=np.float64) / gray.size


def _build_equalization_lut(hist: np.ndarray) -> np.ndarray:
    cdf = np.cumsum(hist, dtype=np.float64)
    occupied = np.flatnonzero(hist)
    if occupied.size == 0:
        return np.arange(256, dtype=np.uint8)
    cdf_min = cdf[occupied[0]]
    denominator = cdf[-1] - cdf_min
    if denominator <= 0:
        return np.arange(256, dtype=np.uint8)
    return np.clip(np.rint((cdf - cdf_min) * (255.0 / denominator)), 0, 255).astype(np.uint8)


def histogram_equalization(image: np.ndarray) -> np.ndarray:
    """Apply global CDF-min histogram equalization to grayscale or RGB."""
    _validate_image(image)
    gray = _to_luminance(image)
    result = _build_equalization_lut(_compute_histogram(gray))[gray]
    return _replace_luminance(image, result)


def histogram_matching(source: np.ndarray, reference: np.ndarray) -> np.ndarray:
    """Match source luminance to reference luminance using CDF lookup."""
    _validate_image(source, "source")
    _validate_image(reference, "reference")
    source_y = _to_luminance(source)
    reference_y = _to_luminance(reference)
    source_cdf = np.cumsum(_compute_histogram(source_y), dtype=np.float64) / source_y.size
    reference_cdf = np.cumsum(_compute_histogram(reference_y), dtype=np.float64) / reference_y.size
    lut = np.clip(np.searchsorted(reference_cdf, source_cdf, side="left"), 0, 255).astype(np.uint8)
    return _replace_luminance(source, lut[source_y])


def _clip_and_redistribute_histogram(hist: np.ndarray, clip_limit: float, tile_pixel_count: int) -> np.ndarray:
    limit = max(1, int(np.floor(clip_limit * tile_pixel_count / 256.0)))
    clipped = np.minimum(hist, limit).astype(np.int64)
    excess = int(np.sum(hist - clipped))
    quotient, remainder = divmod(excess, 256)
    clipped += quotient
    if remainder:
        clipped[:remainder] += 1
    return clipped


def _tile_bounds(length: int, count: int) -> np.ndarray:
    return np.linspace(0, length, count + 1, dtype=np.int64)


def _interpolate_tile_luts(gray: np.ndarray, luts: np.ndarray, row_bounds: np.ndarray, col_bounds: np.ndarray) -> np.ndarray:
    rows, cols = luts.shape[:2]
    row_centers = (row_bounds[:-1] + row_bounds[1:] - 1) / 2.0
    col_centers = (col_bounds[:-1] + col_bounds[1:] - 1) / 2.0
    y_coords = np.arange(gray.shape[0], dtype=np.float64)
    x_coords = np.arange(gray.shape[1], dtype=np.float64)
    r1 = np.clip(np.searchsorted(row_centers, y_coords, side="right"), 0, rows - 1)
    c1 = np.clip(np.searchsorted(col_centers, x_coords, side="right"), 0, cols - 1)
    r0, c0 = np.maximum(r1 - 1, 0), np.maximum(c1 - 1, 0)
    wy = np.zeros_like(y_coords) if rows == 1 else np.clip((y_coords - row_centers[r0]) / np.maximum(row_centers[r1] - row_centers[r0], 1), 0, 1)
    wx = np.zeros_like(x_coords) if cols == 1 else np.clip((x_coords - col_centers[c0]) / np.maximum(col_centers[c1] - col_centers[c0], 1), 0, 1)
    values = gray
    a = luts[r0[:, None], c0[None, :], values].astype(np.float64)
    b = luts[r0[:, None], c1[None, :], values].astype(np.float64)
    c = luts[r1[:, None], c0[None, :], values].astype(np.float64)
    d = luts[r1[:, None], c1[None, :], values].astype(np.float64)
    wy, wx = wy[:, None], wx[None, :]
    return np.clip(np.rint((1-wy)*((1-wx)*a + wx*b) + wy*((1-wx)*c + wx*d)), 0, 255).astype(np.uint8)


def clahe(image: np.ndarray, clip_limit: float = 2.0, tile_grid_size: tuple[int, int] = (8, 8)) -> np.ndarray:
    """Apply CLAHE; grid size is (rows, columns), with bilinear LUT blending."""
    _validate_image(image)
    if not np.isscalar(clip_limit) or not np.isfinite(clip_limit) or clip_limit <= 0:
        raise ValueError("clip_limit must be a positive finite number")
    try:
        tile_rows, tile_cols = tile_grid_size
    except (TypeError, ValueError):
        raise ValueError("tile_grid_size must contain two positive integers") from None
    if (not isinstance(tile_rows, (int, np.integer)) or not isinstance(tile_cols, (int, np.integer))
            or tile_rows <= 0 or tile_cols <= 0):
        raise ValueError("tile_grid_size must contain two positive integers")
    gray = _to_luminance(image)
    height, width = gray.shape
    tile_rows, tile_cols = min(tile_rows, height), min(tile_cols, width)
    row_bounds, col_bounds = _tile_bounds(height, tile_rows), _tile_bounds(width, tile_cols)
    luts = np.empty((tile_rows, tile_cols, 256), dtype=np.uint8)
    for row in range(tile_rows):
        for col in range(tile_cols):
            tile = gray[row_bounds[row]:row_bounds[row + 1], col_bounds[col]:col_bounds[col + 1]]
            hist = _compute_histogram(tile)
            hist = _clip_and_redistribute_histogram(hist, float(clip_limit), tile.size)
            luts[row, col] = _build_equalization_lut(hist)
    enhanced = _interpolate_tile_luts(gray, luts, row_bounds, col_bounds)
    return _replace_luminance(image, enhanced)
