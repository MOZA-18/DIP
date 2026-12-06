"""Unit tests for ``src/core/image_io.py`` (Module 1 core)."""

from __future__ import annotations

import cv2
import numpy as np
import pytest
from PIL import Image

from src.core import image_io


def test_rgb_png_roundtrip_is_lossless(tmp_path, rgb_image):
    path = tmp_path / "rgb.png"
    image_io.save_image(str(path), rgb_image)
    loaded = image_io.load_image(str(path))
    np.testing.assert_array_equal(loaded, rgb_image)
    assert loaded.dtype == np.uint8
    assert loaded.shape == rgb_image.shape


def test_grayscale_png_roundtrip_is_lossless(tmp_path, gray_image):
    path = tmp_path / "gray.png"
    image_io.save_image(str(path), gray_image)
    loaded = image_io.load_image(str(path))
    np.testing.assert_array_equal(loaded, gray_image)
    assert loaded.ndim == 2


def test_save_converts_rgb_to_opencv_bgr(tmp_path, rgb_image):
    path = tmp_path / "bgr.png"
    image_io.save_image(str(path), rgb_image)
    raw = cv2.imread(str(path), cv2.IMREAD_UNCHANGED)
    np.testing.assert_array_equal(raw, rgb_image[..., ::-1])


def test_load_converts_bgr_file_to_rgb(tmp_path):
    # cv2.imwrite expects BGR, so write a BGR array directly.
    rgb = np.array([[[1, 2, 3], [4, 5, 6]]], dtype=np.uint8)
    path = tmp_path / "bgr_in.png"
    assert cv2.imwrite(str(path), rgb[..., ::-1])
    loaded = image_io.load_image(str(path))
    np.testing.assert_array_equal(loaded, rgb)


def test_rgba_load_drops_alpha_channel(tmp_path):
    rgba = np.zeros((4, 4, 4), dtype=np.uint8)
    rgba[..., 0] = 10
    rgba[..., 1] = 20
    rgba[..., 2] = 30
    rgba[..., 3] = 128
    path = tmp_path / "rgba.png"
    Image.fromarray(rgba, mode="RGBA").save(path)

    loaded = image_io.load_image(str(path))
    assert loaded.shape == (4, 4, 3)
    np.testing.assert_array_equal(loaded, np.dstack([np.full((4, 4), v, np.uint8) for v in (10, 20, 30)]))


def test_load_missing_file_raises_value_error(tmp_path):
    with pytest.raises(ValueError):
        image_io.load_image(str(tmp_path / "missing.png"))


def test_save_to_missing_directory_raises_os_error(tmp_path, rgb_image):
    with pytest.raises(OSError):
        image_io.save_image(str(tmp_path / "no_such_dir" / "out.png"), rgb_image)


def test_get_image_info_grayscale(gray_image):
    info = image_io.get_image_info(gray_image)
    assert info == {
        "width": gray_image.shape[1],
        "height": gray_image.shape[0],
        "channels": 1,
        "mode": "Grayscale",
        "dtype": "uint8",
    }


def test_get_image_info_rgb(rgb_image):
    info = image_io.get_image_info(rgb_image)
    assert info == {
        "width": rgb_image.shape[1],
        "height": rgb_image.shape[0],
        "channels": 3,
        "mode": "RGB",
        "dtype": "uint8",
    }


def test_to_ctk_image_downscales_and_preserves_aspect_ratio():
    image = np.zeros((100, 200, 3), dtype=np.uint8)
    ctk_image = image_io.to_ctk_image(image, max_size=(50, 50))
    assert ctk_image._size == (50, 25)


def test_to_ctk_image_does_not_upscale_small_images():
    image = np.zeros((100, 200, 3), dtype=np.uint8)
    ctk_image = image_io.to_ctk_image(image, max_size=(550, 550))
    assert ctk_image._size == (200, 100)


def test_to_ctk_image_supports_grayscale():
    image = np.zeros((40, 80), dtype=np.uint8)
    ctk_image = image_io.to_ctk_image(image, max_size=(40, 40))
    assert ctk_image._size == (40, 20)


def test_to_ctk_image_minimum_size_is_one_pixel():
    image = np.zeros((1, 1, 3), dtype=np.uint8)
    ctk_image = image_io.to_ctk_image(image, max_size=(0, 0))
    assert ctk_image._size == (1, 1)
