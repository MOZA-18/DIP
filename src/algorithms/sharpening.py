import numpy as np
from numpy.lib.stride_tricks import sliding_window_view



# 1. HELPER FUNCTIONS

## validate image (Grayscale, RGB)
def _validate_image(image: np.ndarray) -> np.ndarray:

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

## validate a positive finite numerical parameter
def _validate_positive(value, name):

    if not np.isscalar(value) or not np.isfinite(value) or value <= 0:
        raise ValueError(f"{name} must be a positive finite number.")

## Applies a 2D convolution to greyscale or RGB 
def _convolve( image: np.ndarray, kernel: np.ndarray, padding: str = "reflect") -> np.ndarray:
    _validate_image(image)

    kernel = np.asarray(kernel, dtype=np.float32)

    if kernel.ndim != 2 or kernel.size == 0:
        raise ValueError("Kernel must be a non-empty 2D array.")

    if kernel.shape[0] % 2 == 0 or kernel.shape[1] % 2 == 0:
        raise ValueError("Kernel dimensions must be odd.")

    if not np.all(np.isfinite(kernel)):
        raise ValueError("Kernel must contain finite values.")

    if padding not in ("reflect", "constant"):
        raise ValueError("Padding must be 'reflect' or 'constant'.")

    image = image.astype(np.float32)

    kh, kw = kernel.shape

    pad_h = kh // 2
    pad_w = kw // 2

    flipped_kernel = np.flip(kernel, axis=(0, 1))

    def apply_channel(channel):

        padded = np.pad(
            channel,
            ((pad_h, pad_h), (pad_w, pad_w)),
            mode=padding
        )

        windows = sliding_window_view(
            padded,
            (kh, kw)
        )

        result = np.einsum(
            "ijkl,kl->ij",
            windows,
            flipped_kernel,
            optimize=True
        )

        return result.astype(np.float32)

    if image.ndim == 2:
        return apply_channel(image)

    return np.stack(
        [apply_channel(image[:, :, c]) for c in range(3)],
        axis=2
    ).astype(np.float32)

   
## Generates a normalized 2D Gaussian kernel.
def _gaussian_kernel( kernel_size: int = 5, sigma: float = 1.0) -> np.ndarray:

    if not isinstance(kernel_size, (int, np.integer)):
        raise TypeError("Kernel size must be an integer.")

    if kernel_size <= 0 or kernel_size % 2 == 0:
        raise ValueError("Kernel size must be a positive odd integer.")

    _validate_positive(sigma, "Sigma")

    radius = kernel_size // 2

    coordinates = np.arange(-radius, radius + 1, dtype=np.float32)

    x, y = np.meshgrid(coordinates, coordinates)

    kernel = np.exp(
        -(x**2 + y**2) / (2 * sigma**2)
    )

    kernel /= np.sum(kernel)

    return kernel.astype(np.float32)


## Applies Gaussian blur using the custom convolution function
def _gaussian_blur(
    image: np.ndarray,
    kernel_size: int = 5,
    sigma: float = 1.0
) -> np.ndarray:
    _validate_image(image)

    kernel = _gaussian_kernel(kernel_size, sigma)

    return _convolve(image, kernel)



# 2. LAPLACIAN SHARPENING

def laplacian_sharpening(
    image: np.ndarray,
    alpha: float = 1.0,
    connectivity: int = 4
) -> np.ndarray:
    """
    Sharpens an image using the Laplacian operator.

    connectivity:
        4 -> Four-neighbor Laplacian.
        8 -> Eight-neighbor Laplacian.
    """

    _validate_image(image)
    _validate_positive(alpha, "Alpha")

    if connectivity == 4:

        kernel = np.array([
            [0, -1, 0],
            [-1, 4, -1],
            [0, -1, 0]
        ], dtype=np.float32)

    elif connectivity == 8:

        kernel = np.array([
            [-1, -1, -1],
            [-1,  8, -1],
            [-1, -1, -1]
        ], dtype=np.float32)

    else:
        raise ValueError("Connectivity must be either 4 or 8.")

    image_float = image.astype(np.float32)

    laplacian = _convolve(image, kernel)

    sharpened = image_float + alpha * laplacian

    return np.clip(sharpened, 0, 255).astype(np.uint8)


# 3. UNSHARP MASKING

def unsharp_masking(
    image: np.ndarray,
    amount: float = 1.0,
    kernel_size: int = 5,
    sigma: float = 1.0
) -> np.ndarray:
    """
    Sharpens an image using Unsharp Masking.

    Mask = Original Image - Blurred Image

    Result = Original Image + amount * Mask
    """

    _validate_image(image)
    _validate_positive(amount, "Amount")

    image_float = image.astype(np.float32)

    blurred = _gaussian_blur(
        image,
        kernel_size,
        sigma
    )

    mask = image_float - blurred

    sharpened = image_float + amount * mask

    return np.clip(sharpened, 0, 255).astype(np.uint8)


# 4. HIGH-BOOST FILTERING
def high_boost_filtering(
    image: np.ndarray,
    boost: float = 1.5,
    kernel_size: int = 5,
    sigma: float = 1.0
) -> np.ndarray:
    """
    Sharpens an image using High-Boost Filtering.

    Result = A * Original - Blurred

    A must be greater than or equal to 1.
    """

    _validate_image(image)

    if not np.isscalar(boost) or not np.isfinite(boost) or boost < 1:
        raise ValueError("Boost factor must be finite and >= 1.")

    image_float = image.astype(np.float32)

    blurred = _gaussian_blur(
        image,
        kernel_size,
        sigma
    )

    sharpened = boost * image_float - blurred

    return np.clip(sharpened, 0, 255).astype(np.uint8)


# 5. SOBEL SHARPENING
def sobel_sharpening(
    image: np.ndarray,
    strength: float = 1.0
) -> np.ndarray:
    """
    Sharpens an image using Sobel gradient magnitude.

    Computes horizontal and vertical gradients,
    then adds the gradient magnitude to the original image.
    """

    _validate_image(image)
    _validate_positive(strength, "Strength")

    sobel_x = np.array([
        [-1, 0, 1],
        [-2, 0, 2],
        [-1, 0, 1]
    ], dtype=np.float32)

    sobel_y = np.array([
        [-1, -2, -1],
        [0,   0,  0],
        [1,   2,  1]
    ], dtype=np.float32)

    gx = _convolve(image, sobel_x)
    gy = _convolve(image, sobel_y)

    gradient_magnitude = np.sqrt(gx**2 + gy**2)

    sharpened = (
        image.astype(np.float32)
        + strength * gradient_magnitude
    )

    return np.clip(sharpened, 0, 255).astype(np.uint8)


# 6. PREWITT SHARPENING
def prewitt_sharpening(
    image: np.ndarray,
    strength: float = 1.0
) -> np.ndarray:
    """
    Sharpens an image using Prewitt gradient magnitude.

    Computes horizontal and vertical gradients,
    then adds the gradient magnitude to the original image.
    """

    _validate_image(image)
    _validate_positive(strength, "Strength")

    prewitt_x = np.array([
        [-1, 0, 1],
        [-1, 0, 1],
        [-1, 0, 1]
    ], dtype=np.float32)

    prewitt_y = np.array([
        [-1, -1, -1],
        [0,   0,  0],
        [1,   1,  1]
    ], dtype=np.float32)

    gx = _convolve(image, prewitt_x)
    gy = _convolve(image, prewitt_y)

    gradient_magnitude = np.sqrt(gx**2 + gy**2)

    sharpened = (
        image.astype(np.float32)
        + strength * gradient_magnitude
    )

    return np.clip(sharpened, 0, 255).astype(np.uint8)
