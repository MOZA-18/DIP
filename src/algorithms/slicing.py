# Task 5: Intensity slicing and thresholding algorithms.
import numpy as np

# Constants for converting RGB to luminance. 
# Pulled from https://en.wikipedia.org/wiki/Grayscale#Converting_color_to_grayscale

_LUMA_R, _LUMA_G, _LUMA_B = 0.299, 0.587, 0.114
# Because we have two main modes, binary and background-preserving.
_VALID_MODES = ("binary", "preserve")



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
# First steps: use the validation function to ensure the input image is correct, then check the bounds and mode.
    _validate_image(image)
# Additional checks for the bounds.
    if not isinstance(lower, (int, np.integer)):
        raise TypeError("lower must be an integer")
    if not isinstance(upper, (int, np.integer)):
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
