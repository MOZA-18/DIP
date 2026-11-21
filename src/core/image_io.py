import cv2
import numpy as np
import customtkinter as ctk
from PIL import Image


def load_image(path: str) -> np.ndarray:
    img = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    if img is None:
        raise ValueError(f"Failed to load image: {path}")

    if img.ndim == 3:
        if img.shape[2] == 4:
            img = cv2.cvtColor(img, cv2.COLOR_BGRA2RGB)
        elif img.shape[2] == 3:
            img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    elif img.ndim != 2:
        raise ValueError(f"Unsupported dimensions: {img.shape}")

    return img.astype(np.uint8)


def save_image(path: str, img: np.ndarray) -> None:
    if img.ndim == 3 and img.shape[2] == 3:
        out = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
    else:
        out = img

    if not cv2.imwrite(path, out):
        raise IOError(f"Failed to save image: {path}")


def to_ctk_image(img: np.ndarray, max_size: tuple[int, int] = (550, 550)) -> ctk.CTkImage:
    pil_img = Image.fromarray(img)
    w, h = pil_img.size
    scale = min(max_size[0] / w, max_size[1] / h, 1.0)
    size = (max(1, int(w * scale)), max(1, int(h * scale)))
    return ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=size)


def get_image_info(img: np.ndarray) -> dict[str, str | int]:
    h, w = img.shape[:2]
    ch = 1 if img.ndim == 2 else img.shape[2]
    return {
        "width": w,
        "height": h,
        "channels": ch,
        "mode": "Grayscale" if ch == 1 else "RGB",
        "dtype": str(img.dtype),
    }
