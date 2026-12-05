# Task 5: Intensity slicing, bit-plane slicing, and thresholding algorithms.
from collections.abc import Iterable
import numpy as np

# Constants for converting RGB to luminance. 
# Pulled from https://en.wikipedia.org/wiki/Grayscale#Converting_color_to_grayscale

_LUMA_R, _LUMA_G, _LUMA_B = 0.299, 0.587, 0.114
# Because we have two main modes, binary and background-preserving.
_VALID_MODES = ("binary", "preserve")



def _is_int(value) -> bool:
    """Return True for integers while rejecting booleans (bool subclasses int)."""
    return isinstance(value, (int, np.integer)) and not isinstance(value, (bool, np.bool_))


def _validate_plane(plane: int) -> int:
    if not _is_int(plane):
        raise TypeError("plane must be an integer")
    if not 0 <= plane <= 7:
        raise ValueError("plane must be between 0 and 7")
    return int(plane)


# Function for clear exception handling of the incoming array, instead of repeating the same code.
def _validate_image(image: np.ndarray) -> None:
    if not isinstance(image, np.ndarray):
        raise TypeError("image must be a NumPy array")
    if image.dtype != np.uint8:
        raise ValueError("image must have dtype uint8")
    if image.ndim == 2:
        return
    if image.ndim == 3 and image.shape[2] == 3:
        return
    raise ValueError("image must have shape (H, W) or (H, W, 3)")

# Because we want to support both grayscale and RGB images, we need to convert RGB to luminance for the slicing operation. 
def _to_luminance(image: np.ndarray) -> np.ndarray:
    if image.ndim == 2:
        return image.astype(np.float32)

    rgb = image.astype(np.float32)
    return _LUMA_R * rgb[..., 0] + _LUMA_G * rgb[..., 1] + _LUMA_B * rgb[..., 2]

# Start of the main function for intensity slicing.
def intensity_slice(
    image: np.ndarray,
    lower: int,
    upper: int,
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
    if not _is_int(lower):
        raise TypeError("lower must be an integer")
    if not _is_int(upper):
        raise TypeError("upper must be an integer")
    if not 0 <= lower <= upper <= 255:
        raise ValueError("bounds must satisfy 0 <= lower <= upper <= 255")
    if mode not in _VALID_MODES:
        raise ValueError(f"mode must be one of {_VALID_MODES}, got {mode!r}")

    luminance = _to_luminance(image)
    mask = (luminance >= lower) & (luminance <= upper)

    # Binary mode starts from black, preserve mode starts from the original.
    result = np.zeros_like(image) if mode == "binary" else image.copy()

    # Every selected pixel becomes white (all channels, for RGB).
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

    bitmask = 0
    for plane in planes:
        bitmask |= 1 << _validate_plane(plane)

    return (image & np.uint8(bitmask)).astype(np.uint8)
