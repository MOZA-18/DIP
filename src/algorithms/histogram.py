
"""NumPy implementations of histogram-based image enhancement.

RGB operations use floating-point YCrCb conversion and transform only Y.

Equalization uses the CDF-min formula.
CLAHE uses bilinear interpolation between tile lookup tables.

tile_grid_size is (tile_rows, tile_columns).
clip_limit is a multiplier of the average tile-bin count.

compute_histogram() is an independent analysis utility.
It is not part of the image enhancement pipeline.
"""

import numpy as np


# ---------------------------------------------------------
# Validation
# ---------------------------------------------------------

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
        raise ValueError(
            f"{name} must have shape (H, W) or (H, W, 3)"
        )

    if height == 0 or width == 0:
        raise ValueError(f"{name} must not be empty")


def _validate_clip_limit(clip_limit: float) -> None:
    if isinstance(clip_limit, (bool, np.bool_)):
        raise ValueError(
            "clip_limit must be a positive finite number"
        )

    if not isinstance(
        clip_limit,
        (int, float, np.integer, np.floating)
    ):
        raise ValueError(
            "clip_limit must be a positive finite number"
        )

    if not np.isfinite(clip_limit) or clip_limit <= 0:
        raise ValueError(
            "clip_limit must be a positive finite number"
        )


def _validate_tile_grid_size(tile_grid_size: tuple[int, int]) -> None:
    if not isinstance(tile_grid_size, (tuple, list)):
        raise ValueError(
            "tile_grid_size must contain two positive integers"
        )

    if len(tile_grid_size) != 2:
        raise ValueError(
            "tile_grid_size must contain two positive integers"
        )

    tile_rows, tile_cols = tile_grid_size

    for value in (tile_rows, tile_cols):
        if (
            isinstance(value, (bool, np.bool_))
            or not isinstance(value, (int, np.integer))
            or value <= 0
        ):
            raise ValueError(
                "tile_grid_size must contain two positive integers"
            )


# ---------------------------------------------------------
# Color Space Conversion
# ---------------------------------------------------------

def _to_luminance(image: np.ndarray) -> np.ndarray:
    """Extract luminance from grayscale or RGB image."""

    if image.ndim == 2:
        return image

    rgb = image.astype(np.float32)

    y = (
        np.float32(0.299) * rgb[..., 0]
        + np.float32(0.587) * rgb[..., 1]
        + np.float32(0.114) * rgb[..., 2]
    )

    return np.clip(
        np.rint(y), 0, 255
    ).astype(np.uint8)


def _replace_luminance(
    image: np.ndarray,
    new_y: np.ndarray
) -> np.ndarray:
    """Replace image luminance while preserving chrominance."""

    if image.ndim == 2:
        return np.clip(
            new_y, 0, 255
        ).astype(np.uint8)

    rgb = image.astype(np.float32)

    r = rgb[..., 0]
    g = rgb[..., 1]
    b = rgb[..., 2]

    y = (
        np.float32(0.299) * r
        + np.float32(0.587) * g
        + np.float32(0.114) * b
    )

    cr = (
        (r - y) * np.float32(0.713)
        + np.float32(128.0)
    )

    cb = (
        (b - y) * np.float32(0.564)
        + np.float32(128.0)
    )

    y = np.asarray(new_y, dtype=np.float32)

    rr = y + np.float32(1.403) * (
        cr - np.float32(128.0)
    )

    bb = y + np.float32(1.773) * (
        cb - np.float32(128.0)
    )

    gg = (
        y
        - np.float32(0.299) * rr
        - np.float32(0.114) * bb
    ) / np.float32(0.587)

    result = np.stack((rr, gg, bb), axis=-1)

    return np.clip(
        np.rint(result), 0, 255
    ).astype(np.uint8)


# ---------------------------------------------------------
# Internal Histogram Helper
# ---------------------------------------------------------

def _compute_histogram(gray: np.ndarray) -> np.ndarray:
    """Calculate 256-bin histogram using integer counts."""

    return np.bincount(
        gray.ravel(),
        minlength=256
    ).astype(np.int64, copy=False)


# ---------------------------------------------------------
# Public Histogram Analysis Utility
# ---------------------------------------------------------

def compute_histogram(
    image: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Return histogram counts and normalized CDF.

    This function is intended for analysis and visualization.
    It does not modify the image and is not part of the
    enhancement pipeline.
    """

    _validate_image(image)

    gray = _to_luminance(image)

    hist = _compute_histogram(gray)

    cdf = (
        np.cumsum(hist, dtype=np.float32)
        / np.float32(gray.size)
    )

    return hist, cdf


# ---------------------------------------------------------
# Histogram Equalization
# ---------------------------------------------------------

def _build_equalization_lut(hist: np.ndarray) -> np.ndarray:
    """Build a lookup table using the CDF-min formula."""

    cdf = np.cumsum(
        hist, dtype=np.float32
    )

    occupied = np.flatnonzero(hist)

    if occupied.size == 0:
        return np.arange(256, dtype=np.uint8)

    cdf_min = cdf[occupied[0]]

    denominator = cdf[-1] - cdf_min

    if denominator <= 0:
        return np.arange(256, dtype=np.uint8)

    scale = np.float32(255.0) / denominator

    lut = (cdf - cdf_min) * scale

    return np.clip(
        np.rint(lut), 0, 255
    ).astype(np.uint8)


def histogram_equalization(image: np.ndarray) -> np.ndarray:
    """Apply global histogram equalization to grayscale or RGB."""

    _validate_image(image)

    gray = _to_luminance(image)

    hist = _compute_histogram(gray)

    lut = _build_equalization_lut(hist)

    enhanced = lut[gray]

    return _replace_luminance(image, enhanced)


# ---------------------------------------------------------
# Histogram Matching
# ---------------------------------------------------------

def histogram_matching(
    source: np.ndarray,
    reference: np.ndarray
) -> np.ndarray:
    """Match source luminance distribution to reference luminance."""

    _validate_image(source, "source")
    _validate_image(reference, "reference")

    source_y = _to_luminance(source)
    reference_y = _to_luminance(reference)

    source_hist = _compute_histogram(source_y)
    reference_hist = _compute_histogram(reference_y)

    source_cdf = (
        np.cumsum(source_hist, dtype=np.float32)
        / np.float32(source_y.size)
    )

    reference_cdf = (
        np.cumsum(reference_hist, dtype=np.float32)
        / np.float32(reference_y.size)
    )

    lut = np.searchsorted(
        reference_cdf,
        source_cdf,
        side="left"
    )

    lut = np.clip(
        lut, 0, 255
    ).astype(np.uint8)

    enhanced = lut[source_y]

    return _replace_luminance(source, enhanced)


# ---------------------------------------------------------
# CLAHE Histogram Clipping and Redistribution
# ---------------------------------------------------------

def _clip_and_redistribute_histogram(
    hist: np.ndarray,
    clip_limit: float,
    tile_pixel_count: int
) -> np.ndarray:
    """Clip histogram bins and redistribute excess pixels."""

    limit = max(
        1,
        int(np.floor(
            np.float32(clip_limit)
            * tile_pixel_count
            / 256.0
        ))
    )

    clipped = np.minimum(
        hist, limit
    ).astype(np.int64)

    excess = int(np.sum(hist - clipped))

    quotient, remainder = divmod(excess, 256)

    clipped += quotient

    if remainder:
        clipped[:remainder] += 1

    return clipped


# ---------------------------------------------------------
# CLAHE Tile Boundaries
# ---------------------------------------------------------

def _tile_bounds(length: int, count: int) -> np.ndarray:
    """Calculate tile boundaries."""

    return np.linspace(
        0,
        length,
        count + 1,
        dtype=np.int64
    )


# ---------------------------------------------------------
# CLAHE Bilinear Interpolation
# ---------------------------------------------------------

def _interpolate_tile_luts(
    gray: np.ndarray,
    luts: np.ndarray,
    row_bounds: np.ndarray,
    col_bounds: np.ndarray
) -> np.ndarray:
    """Blend neighboring tile lookup tables using bilinear interpolation."""

    rows, cols = luts.shape[:2]

    row_centers = (
        row_bounds[:-1] + row_bounds[1:] - 1
    ).astype(np.float32) / np.float32(2.0)

    col_centers = (
        col_bounds[:-1] + col_bounds[1:] - 1
    ).astype(np.float32) / np.float32(2.0)

    y_coords = np.arange(
        gray.shape[0], dtype=np.float32
    )

    x_coords = np.arange(
        gray.shape[1], dtype=np.float32
    )

    r1 = np.clip(
        np.searchsorted(
            row_centers, y_coords, side="right"
        ),
        0,
        rows - 1
    )

    c1 = np.clip(
        np.searchsorted(
            col_centers, x_coords, side="right"
        ),
        0,
        cols - 1
    )

    r0 = np.maximum(r1 - 1, 0)
    c0 = np.maximum(c1 - 1, 0)

    if rows == 1:
        wy = np.zeros_like(y_coords)
    else:
        wy = np.clip(
            (y_coords - row_centers[r0])
            / np.maximum(
                row_centers[r1] - row_centers[r0],
                np.float32(1.0)
            ),
            0,
            1
        )

    if cols == 1:
        wx = np.zeros_like(x_coords)
    else:
        wx = np.clip(
            (x_coords - col_centers[c0])
            / np.maximum(
                col_centers[c1] - col_centers[c0],
                np.float32(1.0)
            ),
            0,
            1
        )

    values = gray

    a = luts[
        r0[:, None],
        c0[None, :],
        values
    ].astype(np.float32)

    b = luts[
        r0[:, None],
        c1[None, :],
        values
    ].astype(np.float32)

    c = luts[
        r1[:, None],
        c0[None, :],
        values
    ].astype(np.float32)

    d = luts[
        r1[:, None],
        c1[None, :],
        values
    ].astype(np.float32)

    wy = wy[:, None]
    wx = wx[None, :]

    result = (
        (np.float32(1.0) - wy)
        * (
            (np.float32(1.0) - wx) * a
            + wx * b
        )
        +
        wy
        * (
            (np.float32(1.0) - wx) * c
            + wx * d
        )
    )

    return np.clip(
        np.rint(result), 0, 255
    ).astype(np.uint8)


# ---------------------------------------------------------
# CLAHE
# ---------------------------------------------------------

def clahe(
    image: np.ndarray,
    clip_limit: float = 2.0,
    tile_grid_size: tuple[int, int] = (8, 8)
) -> np.ndarray:
    """Apply Contrast Limited Adaptive Histogram Equalization."""

    _validate_image(image)
    _validate_clip_limit(clip_limit)
    _validate_tile_grid_size(tile_grid_size)

    tile_rows, tile_cols = tile_grid_size

    gray = _to_luminance(image)

    height, width = gray.shape

    tile_rows = min(tile_rows, height)
    tile_cols = min(tile_cols, width)

    row_bounds = _tile_bounds(
        height, tile_rows
    )

    col_bounds = _tile_bounds(
        width, tile_cols
    )

    luts = np.empty(
        (tile_rows, tile_cols, 256),
        dtype=np.uint8
    )

    for row in range(tile_rows):
        for col in range(tile_cols):

            tile = gray[
                row_bounds[row]:row_bounds[row + 1],
                col_bounds[col]:col_bounds[col + 1]
            ]

            hist = _compute_histogram(tile)

            hist = _clip_and_redistribute_histogram(
                hist,
                float(clip_limit),
                tile.size
            )

            luts[row, col] = _build_equalization_lut(
                hist
            )

    enhanced = _interpolate_tile_luts(
        gray,
        luts,
        row_bounds,
        col_bounds
    )

    return _replace_luminance(
        image,
        enhanced
    )
