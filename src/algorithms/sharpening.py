import numbers as np

# helper function to validate an image
# Grayscale image -> one value
# RGB image -> 3 values

def _validate_image(image: np.ndarray) -> np.dp.array:

    if not isinstance(image, np.ndarray):
        raise TypeError("Image must be a NumPy array.")

    if image.dtype != np.uint8:
        raise TypeError("Image must have uint8 data type.")

    if image.ndim not in (2, 3):
        raise ValueError("Image must be either grayscale or RGB.")

    if image.ndim == 3 and image.shape[2] != 3:
        raise ValueError("Color image must have exactly 3 channels.")

    if image.shape[0] == 0 or image.shape[1] == 0:
        raise ValueError("Image dimensions cannot be empty.")

    return image

