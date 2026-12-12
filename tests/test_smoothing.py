"""Unit and edge-case tests for ``src/algorithms/smoothing.py`` (Module 7).

The existing focused tests are kept below; the additional tests cover all valid
kernel sizes and both padding modes, direct helper contracts, parameter
validation, borders, constant/impulse/checkerboard images, RGB handling, and an
independent loop-based reference for every filter.
"""

import numpy as np
import pytest

from reference_impl import (
    binomial_gaussian_kernel,
    reference_box_filter,
    reference_gaussian_filter,
    reference_max_filter,
    reference_median_filter,
    reference_min_filter,
)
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


# ---------------------------------------------------------------------------
# Helpers: pad_image, get_windows, convert_result
# ---------------------------------------------------------------------------


def test_pad_image_zero_and_reflect_match_numpy():
    image = np.array([[1, 2], [3, 4]], dtype=np.uint8)
    for kernel_size in (3, 5, 7):
        p = kernel_size // 2
        np.testing.assert_array_equal(
            smoothing.pad_image(image, kernel_size, "zero"),
            np.pad(image, ((p, p), (p, p)), mode="constant", constant_values=0),
        )
        np.testing.assert_array_equal(
            smoothing.pad_image(image, kernel_size, "reflect"),
            np.pad(image, ((p, p), (p, p)), mode="reflect"),
        )


def test_pad_image_rgb_pads_spatial_axes_only():
    image = np.zeros((2, 3, 3), dtype=np.uint8)
    padded = smoothing.pad_image(image, 3, "reflect")
    assert padded.shape == (4, 5, 3)


@pytest.mark.parametrize("kernel_size", [1, 2, 4, 8, 0, -3, True])
def test_pad_image_rejects_invalid_kernel_size(kernel_size):
    with pytest.raises(ValueError):
        smoothing.pad_image(np.zeros((3, 3), dtype=np.uint8), kernel_size)


def test_pad_image_float_kernel_size_is_not_validated_cleanly():
    # 3.0 == 3 passes the membership test, then np.pad rejects the float
    # pad-width with a TypeError.  This is recorded as a validation defect.
    with pytest.raises(TypeError):
        smoothing.pad_image(np.zeros((3, 3), dtype=np.uint8), 3.0)


@pytest.mark.parametrize("filter_func", FILTERS)
def test_filters_reject_float_kernel_size_with_type_error(filter_func):
    # 3.0 compares equal to 3, so the membership validation passes, and the
    # float pad width is then rejected by np.pad with a TypeError instead of the
    # documented ValueError.  Recorded as a validation defect; see BUG-15.
    with pytest.raises(TypeError):
        filter_func(np.zeros((5, 5), dtype=np.uint8), 3.0)


@pytest.mark.parametrize("padding", ["edge", "wrap", "constant", "", None])
def test_pad_image_rejects_invalid_padding(padding):
    with pytest.raises(ValueError):
        smoothing.pad_image(np.zeros((3, 3), dtype=np.uint8), 3, padding)


@pytest.mark.parametrize("shape", [(2, 2, 1), (2, 2, 2), (2, 2, 4), (4,)])
def test_pad_image_rejects_invalid_shape(shape):
    with pytest.raises(ValueError):
        smoothing.pad_image(np.zeros(shape, dtype=np.uint8), 3)


def test_get_windows_shape_and_values():
    image = np.arange(9, dtype=np.uint8).reshape(3, 3)
    windows = smoothing.get_windows(image, 3, "zero")
    assert windows.shape == (3, 3, 3, 3)
    np.testing.assert_array_equal(
        windows[1, 1],
        np.array([[0, 1, 2], [3, 4, 5], [6, 7, 8]], dtype=np.uint8),
    )


def test_convert_result_clips_and_rounds():
    values = np.array([[-10.4, 0.4, 127.5, 254.6, 300.2]], dtype=np.float32)
    result = smoothing.convert_result(values)
    np.testing.assert_array_equal(result, np.array([[0, 0, 128, 255, 255]], dtype=np.uint8))
    assert result.dtype == np.uint8


# ---------------------------------------------------------------------------
# Known values and filter-specific behaviour
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("kernel_size,expected_center", [(3, 22), (5, 13), (7, 9)])
def test_gaussian_filter_center_value_for_larger_kernels(kernel_size, expected_center):
    size = kernel_size if kernel_size >= 5 else 5
    image = np.zeros((size, size), dtype=np.uint8)
    image[size // 2, size // 2] = 90
    result = smoothing.gaussian_filter(image, kernel_size)
    assert result[size // 2, size // 2] == expected_center


def test_gaussian_kernels_are_normalised_binomial_approximations():
    for kernel_size, kernel in smoothing.GAUSSIAN_KERNELS.items():
        assert kernel.sum() == pytest.approx(1.0)
        np.testing.assert_allclose(kernel, binomial_gaussian_kernel(kernel_size), atol=1e-7)


def test_box_filter_known_3x3_average():
    image = np.arange(25, dtype=np.uint8).reshape(5, 5)
    result = smoothing.box_filter(image, 3, "reflect")
    assert result[1, 1] == int(np.rint(np.mean(image[0:3, 0:3])))


def test_box_filter_corner_uses_reflect_padding():
    image = np.arange(25, dtype=np.uint8).reshape(5, 5)
    padded = np.pad(image.astype(np.float64), 2, mode="reflect")
    expected = int(np.rint(padded[0:5, 0:5].mean()))
    assert smoothing.box_filter(image, 5, "reflect")[0, 0] == expected


def test_box_filter_corner_uses_zero_padding():
    image = np.arange(25, dtype=np.uint8).reshape(5, 5)
    padded = np.pad(image.astype(np.float64), 2, mode="constant")
    expected = int(np.rint(padded[0:5, 0:5].mean()))
    assert smoothing.box_filter(image, 5, "zero")[0, 0] == expected


def test_median_filter_removes_a_single_impulse():
    image = np.zeros((5, 5), dtype=np.uint8)
    image[2, 2] = 255
    result = smoothing.median_filter(image, 3, "reflect")
    assert result[2, 2] == 0


@pytest.mark.parametrize("filter_func", FILTERS)
def test_filters_preserve_constant_image(filter_func):
    image = np.full((7, 9), 55, dtype=np.uint8)
    np.testing.assert_array_equal(filter_func(image), image)


@pytest.mark.parametrize("filter_func", FILTERS)
def test_filters_preserve_shape_dtype_for_all_kernel_sizes(filter_func, rgb_image):
    for kernel_size in (3, 5, 7):
        result = filter_func(rgb_image, kernel_size)
        assert result.shape == rgb_image.shape
        assert result.dtype == np.uint8


@pytest.mark.parametrize("filter_func", FILTERS)
def test_filters_do_not_mutate_rgb_input(filter_func, rgb_image):
    before = rgb_image.copy()
    filter_func(rgb_image, 5, "reflect")
    np.testing.assert_array_equal(rgb_image, before)


def test_min_filter_is_not_greater_than_input_and_max_not_smaller(gray_image):
    minimum = smoothing.min_filter(gray_image, 3, "reflect")
    maximum = smoothing.max_filter(gray_image, 3, "reflect")
    assert np.all(minimum <= gray_image)
    assert np.all(maximum >= gray_image)


@pytest.mark.parametrize(
    "filter_func,reference",
    [
        (smoothing.box_filter, reference_box_filter),
        (smoothing.gaussian_filter, reference_gaussian_filter),
        (smoothing.median_filter, reference_median_filter),
        (smoothing.min_filter, reference_min_filter),
        (smoothing.max_filter, reference_max_filter),
    ],
)
@pytest.mark.parametrize("kernel_size", [3, 5, 7])
@pytest.mark.parametrize("padding", ["reflect", "zero"])
def test_filters_match_independent_reference(filter_func, reference, kernel_size, padding):
    rng = np.random.default_rng(kernel_size * 100 + len(padding))
    image = rng.integers(0, 256, size=(7, 8), dtype=np.uint8)
    expected = reference(image, kernel_size, padding)
    result = filter_func(image, kernel_size, padding)
    assert np.abs(result.astype(int) - expected.astype(int)).max() <= 1


# ---------------------------------------------------------------------------
# Parameter validation
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("filter_func", FILTERS)
@pytest.mark.parametrize("kernel_size", [1, 2, 4, 8, 0, -3, True])
def test_filters_reject_invalid_kernel_size(filter_func, kernel_size):
    with pytest.raises(ValueError):
        filter_func(np.zeros((5, 5), dtype=np.uint8), kernel_size)


@pytest.mark.parametrize("filter_func", FILTERS)
@pytest.mark.parametrize("padding", ["edge", "wrap", "constant", "", None])
def test_filters_reject_invalid_padding(filter_func, padding):
    with pytest.raises(ValueError):
        filter_func(np.zeros((5, 5), dtype=np.uint8), 3, padding)


@pytest.mark.parametrize("filter_func", FILTERS)
def test_filters_reject_non_uint8_image(filter_func):
    with pytest.raises(TypeError):
        filter_func(np.zeros((5, 5), dtype=np.float32))


@pytest.mark.parametrize("filter_func", FILTERS)
@pytest.mark.parametrize("shape", [(2, 2, 1), (2, 2, 4), (4,)])
def test_filters_reject_invalid_image_shape(filter_func, shape):
    with pytest.raises(ValueError):
        filter_func(np.zeros(shape, dtype=np.uint8))


@pytest.mark.parametrize("filter_func", FILTERS)
@pytest.mark.parametrize("shape", [(1, 1), (1, 5), (2, 2), (3, 3)])
def test_filters_handle_small_images(filter_func, shape):
    image = np.arange(np.prod(shape), dtype=np.uint8).reshape(shape)
    result = filter_func(image, 3)
    assert result.shape == shape
    assert result.dtype == np.uint8