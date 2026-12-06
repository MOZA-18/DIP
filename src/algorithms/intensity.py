import numpy as np
import cv2


def apply_to_luminance(image, transform, color_order="RGB"):
    """
    Apply transformation to Grayscale or the Y channel of RGB/BGR images.
    """

    if not isinstance(image, np.ndarray):
        raise TypeError("Image must be a NumPy array.")

    if image.dtype != np.uint8:
        raise TypeError("Image must have uint8 dtype.")

    if image.size == 0:
        raise ValueError("Image cannot be empty.")

    if color_order not in ("RGB", "BGR"):
        raise ValueError("color_order must be 'RGB' or 'BGR'.")

    # Grayscale image
    if image.ndim == 2:
        image = image.astype(np.float32)

        result = transform(image)

        return np.clip(result, 0, 255).astype(np.uint8)

    # Color image
    if image.ndim != 3 or image.shape[2] != 3:
        raise ValueError("Image must have shape (H, W) or (H, W, 3).")

    if color_order == "RGB":
        to_ycrcb = cv2.COLOR_RGB2YCrCb
        from_ycrcb = cv2.COLOR_YCrCb2RGB

    else:
        to_ycrcb = cv2.COLOR_BGR2YCrCb
        from_ycrcb = cv2.COLOR_YCrCb2BGR

    # Convert image to YCrCb
    ycrcb = cv2.cvtColor(image, to_ycrcb)

    # Extract Y channel
    y = ycrcb[:, :, 0].astype(np.float32)

    # Apply transformation to Y only
    new_y = transform(y)

    # Replace Y channel
    ycrcb[:, :, 0] = np.clip(new_y, 0, 255).astype(np.uint8)

    # Convert back to RGB/BGR
    result = cv2.cvtColor(ycrcb, from_ycrcb)

    return result


def is_valid_number(value):
    return (
        isinstance(value, (int, float, np.integer, np.floating))
        and not isinstance(value, (bool, np.bool_))
        and np.isfinite(value)
    )


# s = (L - 1) - r --> for 8-bit image: s = 255 - r
def negative(image: np.ndarray, color_order: str = "RGB") -> np.ndarray:

    def transform(values):
        result = 255.0 - values
        return result

    return apply_to_luminance(image, transform, color_order)


# s = c * log(1 + r)
# c = 255 / log(256)
# log(1 + x) = log1p(x) --> this is better
def log_transform(image: np.ndarray, color_order: str = "RGB") -> np.ndarray:

    c = 255.0 / np.log1p(255)

    def transform(values):
        result = c * np.log1p(values)
        return result

    return apply_to_luminance(image, transform, color_order)


# s = 255 * ((r / 255) ** gamma)
def gamma_correction(
    image: np.ndarray,
    gamma: float = 1.0,
    color_order: str = "RGB"
) -> np.ndarray:

    if not is_valid_number(gamma) or gamma <= 0:
        raise ValueError("Gamma must be a finite positive number.")

    gamma = float(gamma)

    def transform(values):
        normalized = values / 255.0
        result = 255.0 * np.power(normalized, gamma)
        return result

    return apply_to_luminance(image, transform, color_order)


#============================================================================+
#        -> (s1 / r1) * r                               , if:  0 <= r <= r1  |
# s(r) = -> s1 + ((s2 - s1) / (r2 - r1)) * (r - r1)     , if: r1 < r <= r2  |
#        -> s2 + ((255 - s2) / (255 - r2)) * (r - r2)   , if: r > r2         |
#============================================================================+
def contrast_stretching(
    image: np.ndarray,
    r1: float = 50,
    r2: float = 200,
    s1: float = 0,
    s2: float = 255,
    color_order: str = "RGB"
) -> np.ndarray:

    parameters = (r1, r2, s1, s2)

    if not all(is_valid_number(value) for value in parameters):
        raise ValueError("Control points must be finite numbers.")

    r1, r2, s1, s2 = map(float, parameters)

    if not (0 <= r1 < r2 <= 255):
        raise ValueError("Invalid input control points.")

    if not (0 <= s1 <= s2 <= 255):
        raise ValueError("Invalid output control points.")

    def transform(values):

        result = np.zeros_like(values)

        segment1 = values <= r1
        segment2 = (values > r1) & (values <= r2)
        segment3 = values > r2

        if r1 > 0:
            result[segment1] = (s1 / r1) * values[segment1]
        else:
            result[segment1] = s1

        result[segment2] = (
            s1 + ((s2 - s1) / (r2 - r1)) * (values[segment2] - r1)
        )

        if r2 < 255:
            result[segment3] = (
                s2 + ((255 - s2) / (255 - r2)) * (values[segment3] - r2)
            )
        else:
            result[segment3] = s2

        return result

    return apply_to_luminance(image, transform, color_order)