# Task 5: Intensity slicing and thresholding algorithms.

import numpy as np


def intensity_slice(
    image: np.ndarray,
    lower: int,
    upper: int,
) -> np.ndarray:
    
    if not isinstance(image, np.ndarray):
        raise TypeError("image must be a NumPy array")
    if image.dtype != np.uint8:
        raise ValueError("image must have dtype uint8")
    if image.ndim == 2:
        pass
    elif image.ndim == 3 and image.shape[2] == 3:
        pass
    else:
        raise ValueError("image must have shape (H, W) or (H, W, 3)")
    if not isinstance(lower, (int, np.integer)):
        raise TypeError("lower must be an integer")
    if not isinstance(upper, (int, np.integer)):
        raise TypeError("upper must be an integer")
    if not 0 <= lower <= upper <= 255:
        raise ValueError("bounds must satisfy 0 <= lower <= upper <= 255")

    selected = (image >= lower) & (image <= upper)
    return np.where(selected, 255, 0).astype(np.uint8)