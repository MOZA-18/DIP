from collections.abc import Iterable
import numpy as np

# ITU-R BT.601 luma weights (green highest to match human eye sensitivity)
_LUMA_R, _LUMA_G, _LUMA_B = 0.299, 0.587, 0.114
_VALID_MODES = ("binary", "preserve")


def _mask_to_binary(mask: np.ndarray, shape: tuple[int, ...]) -> np.ndarray:
    result = np.zeros(shape, dtype=np.uint8)
    result[mask] = 255
    return result


def _validate_image(image: np.ndarray) -> None:
    if not isinstance(image, np.ndarray):
        raise TypeError("image must be a NumPy array")
    if image.dtype != np.uint8:
        raise ValueError("image must have dtype uint8")
    if image.size == 0:
        raise ValueError("image cannot be empty")
    if image.ndim == 2 or (image.ndim == 3 and image.shape[2] == 3):
        return
    raise ValueError("image must have shape (H, W) or (H, W, 3)")


def _to_luminance(image: np.ndarray) -> np.ndarray:
    if image.ndim == 2:
        return image.astype(np.float32)

    rgb = image.astype(np.float32)
    return _LUMA_R * rgb[..., 0] + _LUMA_G * rgb[..., 1] + _LUMA_B * rgb[..., 2]


def intensity_slice(
    image: np.ndarray,
    lower: float = 100,
    upper: float = 180,
    mode: str = "binary",
) -> np.ndarray:
    """Highlight pixels whose luminance falls inside [lower, upper]."""
    _validate_image(image)
    if not 0 <= lower <= upper <= 255:
        raise ValueError("bounds must satisfy 0 <= lower <= upper <= 255")
    if mode not in _VALID_MODES:
        raise ValueError(f"mode must be one of {_VALID_MODES}, got {mode!r}")

    # 2D luminance mask avoids per-channel RGB color speckles
    luminance = _to_luminance(image)
    mask = (luminance >= lower) & (luminance <= upper)

    result = np.zeros_like(image) if mode == "binary" else image.copy()
    result[mask] = 255
    return result


def extract_bit_plane(image: np.ndarray, plane: int = 7) -> np.ndarray:
    """Extract a single bit plane (0=LSB .. 7=MSB) scaled to 0 or 255."""
    _validate_image(image)
    if not 0 <= plane <= 7:
        raise ValueError("plane must be between 0 and 7")
    # Shift bit k to bit 0, isolate with & 1, scale 0/1 -> 0/255 for display
    return (((image >> plane) & 1) * 255).astype(np.uint8)


def reconstruct_from_planes(
    image: np.ndarray,
    planes: Iterable[int] = (7, 6, 5),
) -> np.ndarray:
    """Reconstruct an image keeping only the selected bit planes (0..7)."""
    _validate_image(image)

    # Combine selected planes into one 8-bit mask for a single bitwise AND
    bitmask = 0
    for plane in planes:
        if not 0 <= plane <= 7:
            raise ValueError("plane must be between 0 and 7")
        bitmask |= int(1 << plane)

    return image & np.uint8(bitmask)


def global_threshold(image: np.ndarray, threshold: float = 128) -> np.ndarray:
    """Binarize an image using a fixed luminance threshold (s = 255 if r > T else 0)."""
    _validate_image(image)
    if not 0 <= threshold <= 255:
        raise ValueError("threshold must be between 0 and 255")

    return _mask_to_binary(_to_luminance(image) > threshold, image.shape)


def otsu_threshold(image: np.ndarray) -> np.ndarray:
    """Automatically binarize an image using Otsu's between-class variance method."""
    _validate_image(image)
    gray = np.rint(_to_luminance(image)).astype(np.uint8)
    hist = np.bincount(gray.ravel(), minlength=256).astype(np.float64)
    probs = hist / hist.sum()

    # Evaluate between-class variance sigma_B^2(t) across all 0..255 thresholds at once
    w0 = np.cumsum(probs)
    w1 = 1.0 - w0
    cum_mean = np.cumsum(np.arange(256, dtype=np.float64) * probs)
    total_mean = cum_mean[-1]

    denom = w0 * w1
    between_var = np.divide(
        (total_mean * w0 - cum_mean) ** 2,
        denom,
        out=np.zeros_like(denom),
        where=denom > 0,
    )
    return _mask_to_binary(gray > int(np.argmax(between_var)), image.shape)


def adaptive_threshold(
    image: np.ndarray,
    block_size: int = 11,
    c: float = 2.0,
) -> np.ndarray:
    """Binarize an image using the local neighborhood mean minus constant c."""
    _validate_image(image)
    if not isinstance(block_size, (int, np.integer)):
        raise TypeError("block_size must be an integer")
    if block_size < 3 or block_size % 2 == 0:
        raise ValueError("block_size must be an odd integer >= 3")
    c_val = float(c)
    if not np.isfinite(c_val):
        raise ValueError("c must be finite")

    lum = _to_luminance(image)
    pad = block_size // 2
    padded = np.pad(lum.astype(np.float64), pad, mode="edge")
    # 2D integral image (summed-area table) gives O(1) window sums regardless of block_size
    sat = np.pad(padded, ((1, 0), (1, 0))).cumsum(axis=0).cumsum(axis=1)
    local_mean = (
        sat[block_size:, block_size:]
        - sat[:-block_size, block_size:]
        - sat[block_size:, :-block_size]
        + sat[:-block_size, :-block_size]
    ) / (block_size * block_size)

    return _mask_to_binary(lum > (local_mean - c_val), image.shape)
