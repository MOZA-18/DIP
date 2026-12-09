import numpy as np

# Padding
def pad_image( image: np.ndarray, kernel_size: int, padding: str = "reflect" ) -> np.ndarray:
    if kernel_size not in (3, 5, 7):
        raise ValueError("Kernel size must be 3, 5, or 7")

    if image.dtype != np.uint8:
        raise TypeError("Image must have dtype uint8")

    p = kernel_size // 2
    if image.ndim == 2:
        pad_width = ( (p, p), (p, p) )
    elif image.ndim == 3 and image.shape[2] == 3:
        pad_width = ((p, p), (p, p), (0, 0))
    else:
        raise ValueError("Image must be grayscale or RGB")

    if padding == "zero":
        return np.pad( image, pad_width, mode="constant", constant_values=0 )

    elif padding == "reflect":
        return np.pad( image, pad_width, mode="reflect" )

    raise ValueError("Padding must be 'zero' or 'reflect'")


# Window Extraction
def get_windows( image: np.ndarray, kernel_size: int, padding: str = "reflect" ) -> np.ndarray:

    padded = pad_image(image, kernel_size, padding)

    return np.lib.stride_tricks.sliding_window_view ( padded, (kernel_size, kernel_size), axis=(0, 1) )


# Result Conversion
def convert_result(result: np.ndarray) -> np.ndarray:
    result = np.clip(result, 0, 255)
    return np.rint(result).astype(np.uint8)


# Box Filter
def box_filter( image: np.ndarray, kernel_size: int = 3, padding: str = "reflect" ) -> np.ndarray:

    windows = get_windows(image, kernel_size, padding)

    result = windows.astype(np.float32).mean(axis=(-2, -1))

    return convert_result(result)


# Predefined Gaussian Kernels
GAUSSIAN_KERNELS = {
    3: np.array([
        [1, 2, 1],
        [2, 4, 2],
        [1, 2, 1]
    ], dtype=np.float32) / 16,

    5: np.array([
        [1, 4, 6, 4, 1],
        [4, 16, 24, 16, 4],
        [6, 24, 36, 24, 6],
        [4, 16, 24, 16, 4],
        [1, 4, 6, 4, 1]
    ], dtype=np.float32) / 256,

    7: np.array([
        [1, 6, 15, 20, 15, 6, 1],
        [6, 36, 90, 120, 90, 36, 6],
        [15, 90, 225, 300, 225, 90, 15],
        [20, 120, 300, 400, 300, 120, 20],
        [15, 90, 225, 300, 225, 90, 15],
        [6, 36, 90, 120, 90, 36, 6],
        [1, 6, 15, 20, 15, 6, 1]
    ], dtype=np.float32) / 4096
}


# Gaussian Filter
def gaussian_filter( image: np.ndarray, kernel_size: int = 3, padding: str = "reflect" ) -> np.ndarray:

    if kernel_size not in GAUSSIAN_KERNELS:
        raise ValueError("Kernel size must be 3, 5, or 7")

    windows = get_windows(image, kernel_size, padding)

    kernel = GAUSSIAN_KERNELS[kernel_size]

    result = ( windows.astype(np.float32) * kernel ).sum(axis=(-2, -1))

    return convert_result(result)


# Median Filter
def median_filter( image: np.ndarray, kernel_size: int = 3, padding: str = "reflect" ) -> np.ndarray:

    windows = get_windows(image, kernel_size, padding)

    result = np.median(windows, axis=(-2, -1))

    return convert_result(result)


# Min Filter
def min_filter( image: np.ndarray, kernel_size: int = 3, padding: str = "reflect" ) -> np.ndarray:

    windows = get_windows(image, kernel_size, padding)

    result = windows.min(axis=(-2, -1))

    return convert_result(result)


# Max Filter
def max_filter( image: np.ndarray, kernel_size: int = 3, padding: str = "reflect" ) -> np.ndarray:

    windows = get_windows(image, kernel_size, padding)

    result = windows.max(axis=(-2, -1))

    return convert_result(result)
