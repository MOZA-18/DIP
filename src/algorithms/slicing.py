from collections.abc import Iterable
import numpy as np

# ITU-R BT.601 luma weights (human eye is most sensitive to green)
_LUMA_R, _LUMA_G, _LUMA_B = 0.299, 0.587, 0.114
_VALID_MODES = ("binary", "preserve")


def _is_int(value) -> bool:
    # bool subclasses int in Python, so reject it explicitly
    return isinstance(value, (int, np.integer)) and not isinstance(value, (bool, np.bool_))


def _is_number(value) -> bool:
    return isinstance(value, (int, float, np.integer, np.floating)) and not isinstance(
        value, (bool, np.bool_)
    )


def _validate_plane(plane: int) -> int:
    if not _is_int(plane):
        raise TypeError("plane must be an integer")
    if not 0 <= plane <= 7:
        raise ValueError("plane must be between 0 and 7")
    return int(plane)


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
    if image.ndim == 2:
        return
    if image.ndim == 3 and image.shape[2] == 3:
        return
    raise ValueError("image must have shape (H, W) or (H, W, 3)")


def _to_luminance(image: np.ndarray) -> np.ndarray:
    if image.ndim == 2:
        return image.astype(np.float32)

    rgb = image.astype(np.float32)
    return _LUMA_R * rgb[..., 0] + _LUMA_G * rgb[..., 1] + _LUMA_B * rgb[..., 2]


def intensity_slice(
    image: np.ndarray,
    lower: float,
    upper: float,
    mode: str = "binary",
) -> np.ndarray:
    """Highlight pixels whose luminance falls inside [lower, upper].

    Args:
        image: Input image of shape (H, W) or (H, W, 3), dtype uint8.
        lower: Inclusive lower intensity bound (0..255).
        upper: Inclusive upper intensity bound (lower..255).
        mode: 'binary' (0/255) or 'preserve' (keep outside pixels).
    Returns:
        Processed image with the same shape and dtype uint8.
    """
    _validate_image(image)
    if not _is_number(lower):
        raise TypeError("lower must be a real number")
    if not _is_number(upper):
        raise TypeError("upper must be a real number")
    if not 0 <= lower <= upper <= 255:
        raise ValueError("bounds must satisfy 0 <= lower <= upper <= 255")
    if mode not in _VALID_MODES:
        raise ValueError(f"mode must be one of {_VALID_MODES}, got {mode!r}")

    # Use 2D luminance on RGB so every pixel gets one decision (no colour speckles)
    luminance = _to_luminance(image)
    mask = (luminance >= lower) & (luminance <= upper)

    # copy() keeps the original intact for Undo/Redo
    result = np.zeros_like(image) if mode == "binary" else image.copy()
    result[mask] = 255
    return result


def extract_bit_plane(image: np.ndarray, plane: int) -> np.ndarray:
    """Extract a single bit plane (0=LSB .. 7=MSB) scaled to 0 or 255.

    Args:
        image: Input image of shape (H, W) or (H, W, 3), dtype uint8.
        plane: Bit position in 0..7.
    Returns:
        Binary uint8 image (values 0 and 255) with the same shape.
    """
    _validate_image(image)
    plane = _validate_plane(plane)
    # Shift bit k to LSB, isolate with & 1, scale 0/1 -> 0/255 for display
    return (((image >> plane) & 1) * 255).astype(np.uint8)


def reconstruct_from_planes(image: np.ndarray, planes: Iterable[int]) -> np.ndarray:
    """Reconstruct an image keeping only the selected bit planes (0..7).

    Args:
        image: Input image of shape (H, W) or (H, W, 3), dtype uint8.
        planes: Iterable of bit plane indices in 0..7.
    Returns:
        Reconstructed uint8 image with the same shape.
    """
    _validate_image(image)
    if isinstance(planes, (str, bytes)):
        raise TypeError("planes must be an iterable of integers")

    # Combine selected planes into one 8-bit mask so reconstruction is a single bitwise AND
    bitmask = 0
    for plane in planes:
        bitmask |= 1 << _validate_plane(plane)

    return (image & np.uint8(bitmask)).astype(np.uint8)


def global_threshold(image: np.ndarray, threshold: float) -> np.ndarray:
    """Binarize an image using a fixed luminance threshold (s = 255 if r > T else 0).

    Args:
        image: Input image of shape (H, W) or (H, W, 3), dtype uint8.
        threshold: Cutoff intensity in 0..255 (strictly greater passes).
    Returns:
        Binary uint8 image (values 0 and 255) with the same shape.
    """
    _validate_image(image)
    if not _is_number(threshold):
        raise TypeError("threshold must be a real number")
    if not 0 <= threshold <= 255:
        raise ValueError("threshold must be between 0 and 255")

    return _mask_to_binary(_to_luminance(image) > threshold, image.shape)


def otsu_threshold(image: np.ndarray) -> np.ndarray:
    """Automatically binarize an image using Otsu's between-class variance method.

    Args:
        image: Input image of shape (H, W) or (H, W, 3), dtype uint8.
    Returns:
        Binary uint8 image (values 0 and 255) with the same shape.
    """
    _validate_image(image)
    gray = np.rint(_to_luminance(image)).astype(np.uint8)
    hist = np.bincount(gray.ravel(), minlength=256).astype(np.float64)
    probs = hist / hist.sum()

    # Maximize between-class variance across all 0..255 candidates at once
    w0 = np.cumsum(probs)
    w1 = 1.0 - w0
    cum_mean = np.cumsum(np.arange(256, dtype=np.float64) * probs)
    total_mean = cum_mean[-1]

    # Safe divide skips empty classes (denom == 0) to handle uniform images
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
    """Binarize an image using the local neighborhood mean minus constant `c`.

    Args:
        image: Input image of shape (H, W) or (H, W, 3), dtype uint8.
        block_size: Odd window size >= 3 around each pixel.
        c: Constant subtracted from the local mean threshold.
    Returns:
        Binary uint8 image (values 0 and 255) with the same shape.
    """
    _validate_image(image)
    if not _is_int(block_size):
        raise TypeError("block_size must be an integer")
    if block_size < 3 or block_size % 2 == 0:
        raise ValueError("block_size must be an odd integer >= 3")
    if not _is_number(c):
        raise TypeError("c must be a real number")
    if not np.isfinite(c):
        raise ValueError("c must be finite")

    lum = _to_luminance(image)
    pad = block_size // 2
    padded = np.pad(lum.astype(np.float64), pad, mode="edge")
    # 2D integral image (summed-area table): O(1) window sum per pixel regardless of block_size
    sat = np.pad(padded, ((1, 0), (1, 0))).cumsum(axis=0).cumsum(axis=1)
    # Inclusion-exclusion: bottom_right - top_right - bottom_left + top_left
    local_mean = (
        sat[block_size:, block_size:]
        - sat[:-block_size, block_size:]
        - sat[block_size:, :-block_size]
        + sat[:-block_size, :-block_size]
    ) / (block_size * block_size)

    return _mask_to_binary(lum > (local_mean - float(c)), image.shape)
