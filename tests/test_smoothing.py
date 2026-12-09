"""Unit tests for ``src/core/smoothing.py`` (Module 7 core)."""

import numpy as np
import pytest

from src.algorithms import smoothing


FILTERS = [
    smoothing.box_filter,
    smoothing.gaussian_filter,
    smoothing.median_filter,
    smoothing.min_filter,
    smoothing.max_filter,
]


@pytest.mark.parametrize("filter_func", FILTERS)
def test_filter_preserves_grayscale_shape_and_dtype( gray_image, filter_func ):
    result = filter_func(gray_image)

    assert result.shape == gray_image.shape
    assert result.dtype == np.uint8


@pytest.mark.parametrize("filter_func", FILTERS)
def test_filter_preserves_rgb_shape_and_dtype( rgb_image, filter_func ):
    result = filter_func(rgb_image)

    assert result.shape == rgb_image.shape
    assert result.dtype == np.uint8


@pytest.mark.parametrize("filter_func", FILTERS)
def test_filter_does_not_modify_original_image( gray_image, filter_func ):
    original = gray_image.copy()

    filter_func(gray_image)

    np.testing.assert_array_equal(gray_image, original)


def test_box_filter_center_value():
    image = np.array([
        [0, 0, 0],
        [0, 90, 0],
        [0, 0, 0]
    ], dtype=np.uint8)

    result = smoothing.box_filter(image)

    assert result[1, 1] == 10


def test_gaussian_filter_center_value():
    image = np.array([
        [0, 0, 0],
        [0, 90, 0],
        [0, 0, 0]
    ], dtype=np.uint8)

    result = smoothing.gaussian_filter(image)

    assert result[1, 1] == 22


def test_median_filter_center_value():
    image = np.array([
        [0, 0, 0],
        [0, 90, 0],
        [0, 0, 0]
    ], dtype=np.uint8)

    result = smoothing.median_filter(image)

    assert result[1, 1] == 0


def test_min_filter_center_value():
    image = np.array([
        [0, 0, 0],
        [0, 90, 0],
        [0, 0, 0]
    ], dtype=np.uint8)

    result = smoothing.min_filter(image)

    assert result[1, 1] == 0


def test_max_filter_center_value():
    image = np.array([
        [0, 0, 0],
        [0, 90, 0],
        [0, 0, 0]
    ], dtype=np.uint8)

    result = smoothing.max_filter(image)

    assert result[1, 1] == 90