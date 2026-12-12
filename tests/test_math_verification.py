"""Independent mathematical verification of the implemented algorithms.

The checks in this file use textbook/reference implementations (see
``tests/reference_impl.py``) or exhaustive enumeration over the uint8 domain.
They are intentionally redundant with some unit tests: here the goal is to
verify the mathematics, not only the public API.
"""

from __future__ import annotations

import numpy as np
import pytest

from reference_impl import (
    SOBEL_X,
    SOBEL_Y,
    binomial_gaussian_kernel,
    brute_force_otsu_threshold,
    naive_adaptive_threshold,
    piecewise_contrast_stretch,
    reference_box_filter,
    reference_gaussian_filter,
    reference_gradient_sharpen,
    reference_histogram_equalization,
    reference_histogram_matching,
    reference_laplacian_sharpening,
    reference_max_filter,
    reference_median_filter,
    reference_min_filter,
    reference_unsharp_masking,
)
from src.algorithms import histogram, intensity, sharpening, slicing, smoothing


def test_negative_formula_exhaustive():
    values = np.arange(256, dtype=np.uint8).reshape(16, 16)
    np.testing.assert_array_equal(intensity.negative(values), 255 - values)


def test_log_formula_exhaustive():
    values = np.arange(256, dtype=np.uint8).reshape(16, 16)
    c = 255.0 / np.log1p(255.0)
    expected = c * np.log1p(values.astype(np.float64))
    actual = intensity.log_transform(values).astype(np.float64)
    assert np.abs(actual - expected).max() <= 1.0


@pytest.mark.parametrize("gamma", [0.1, 0.5, 1.0, 2.0, 5.0])
def test_gamma_formula_exhaustive(gamma):
    values = np.arange(256, dtype=np.uint8).reshape(16, 16)
    expected = 255.0 * (values.astype(np.float64) / 255.0) ** gamma
    actual = intensity.gamma_correction(values, gamma).astype(np.float64)
    assert np.abs(actual - expected).max() <= 1.0


def test_contrast_stretch_matches_reference():
    values = np.arange(256, dtype=np.uint8).reshape(16, 16)
    for r1, r2, s1, s2 in ((0, 255, 0, 255), (50, 200, 30, 220), (10, 240, 0, 255)):
        expected = piecewise_contrast_stretch(values, r1, r2, s1, s2)
        actual = intensity.contrast_stretching(values, r1, r2, s1, s2).astype(np.float64)
        assert np.abs(actual - expected).max() <= 1.0


def test_bit_plane_extraction_exhaustive():
    values = np.arange(256, dtype=np.uint8).reshape(16, 16)
    for plane in range(8):
        expected = (((values >> plane) & 1) * 255).astype(np.uint8)
        np.testing.assert_array_equal(slicing.extract_bit_plane(values, plane), expected)


def test_bit_plane_reconstruction_exhaustive():
    values = np.arange(256, dtype=np.uint8).reshape(16, 16)
    subsets = [(), (0,), (7,), (7, 6, 5), (0, 2, 4, 6), tuple(range(8))]
    for subset in subsets:
        mask = 0
        for plane in subset:
            mask |= 1 << plane
        expected = (values & np.uint8(mask)).astype(np.uint8)
        np.testing.assert_array_equal(
            slicing.reconstruct_from_planes(values, subset), expected
        )


@pytest.mark.parametrize(
    "image",
    [
        np.array([[10, 10, 200, 200], [10, 200, 200, 10]], dtype=np.uint8),
        np.arange(256, dtype=np.uint8).reshape(16, 16),
        np.full((8, 8), 42, dtype=np.uint8),
    ],
)
def test_otsu_matches_brute_force(image):
    threshold = brute_force_otsu_threshold(image)
    expected = slicing.global_threshold(image, threshold)
    np.testing.assert_array_equal(slicing.otsu_threshold(image), expected)


def test_otsu_matches_brute_force_on_random_images():
    rng = np.random.default_rng(12345)
    for _ in range(20):
        image = rng.integers(0, 256, size=(9, 11), dtype=np.uint8)
        threshold = brute_force_otsu_threshold(image)
        np.testing.assert_array_equal(
            slicing.otsu_threshold(image), slicing.global_threshold(image, threshold)
        )


@pytest.mark.parametrize("block_size", [3, 5, 7, 11])
def test_adaptive_threshold_matches_naive_integral_image(block_size):
    rng = np.random.default_rng(block_size)
    for _ in range(3):
        image = rng.integers(0, 256, size=(13, 10), dtype=np.uint8)
        expected = naive_adaptive_threshold(image, block_size, c=2.5)
        np.testing.assert_array_equal(
            slicing.adaptive_threshold(image, block_size, c=2.5), expected
        )


def test_global_threshold_truth_table():
    values = np.arange(256, dtype=np.uint8).reshape(16, 16)
    for threshold in (0, 1, 127, 128, 254, 255):
        expected = np.where(values > threshold, 255, 0).astype(np.uint8)
        np.testing.assert_array_equal(slicing.global_threshold(values, threshold), expected)


def test_intensity_slice_truth_table():
    values = np.arange(256, dtype=np.uint8).reshape(16, 16)
    for lower, upper in ((0, 0), (0, 255), (100, 150), (255, 255)):
        mask = (values >= lower) & (values <= upper)
        expected_binary = np.where(mask, 255, 0).astype(np.uint8)
        expected_preserve = values.copy()
        expected_preserve[mask] = 255
        np.testing.assert_array_equal(
            slicing.intensity_slice(values, lower, upper, mode="binary"), expected_binary
        )
        np.testing.assert_array_equal(
            slicing.intensity_slice(values, lower, upper, mode="preserve"), expected_preserve
        )


# ---------------------------------------------------------------------------
# Histogram, smoothing and sharpening mathematics
# ---------------------------------------------------------------------------


def test_histogram_equalization_matches_reference_exhaustively():
    values = np.arange(256, dtype=np.uint8).reshape(16, 16)
    np.testing.assert_array_equal(
        histogram.histogram_equalization(values),
        reference_histogram_equalization(values),
    )
    rng = np.random.default_rng(31415)
    for _ in range(5):
        image = rng.integers(0, 256, size=(9, 13), dtype=np.uint8)
        np.testing.assert_array_equal(
            histogram.histogram_equalization(image),
            reference_histogram_equalization(image),
        )


def test_histogram_matching_matches_reference_on_random_images():
    rng = np.random.default_rng(2718)
    for _ in range(10):
        source = rng.integers(0, 256, size=(7, 11), dtype=np.uint8)
        reference = rng.integers(0, 256, size=(9, 5), dtype=np.uint8)
        np.testing.assert_array_equal(
            histogram.histogram_matching(source, reference),
            reference_histogram_matching(source, reference),
        )


def test_clahe_single_tile_matches_global_equalization():
    rng = np.random.default_rng(1618)
    image = rng.integers(0, 256, size=(12, 15), dtype=np.uint8)
    np.testing.assert_array_equal(
        histogram.clahe(image, clip_limit=1000.0, tile_grid_size=(1, 1)),
        histogram.histogram_equalization(image),
    )


@pytest.mark.parametrize("kernel_size", [3, 5, 7])
@pytest.mark.parametrize("padding", ["reflect", "zero"])
def test_smoothing_filters_match_reference(kernel_size, padding):
    rng = np.random.default_rng(kernel_size)
    image = rng.integers(0, 256, size=(7, 9), dtype=np.uint8)
    pairs = (
        (smoothing.box_filter, reference_box_filter),
        (smoothing.gaussian_filter, reference_gaussian_filter),
        (smoothing.median_filter, reference_median_filter),
        (smoothing.min_filter, reference_min_filter),
        (smoothing.max_filter, reference_max_filter),
    )
    for actual_func, reference_func in pairs:
        expected = reference_func(image, kernel_size, padding)
        actual = actual_func(image, kernel_size, padding)
        assert np.abs(actual.astype(int) - expected.astype(int)).max() <= 1


def test_gaussian_kernels_match_binomial_definition():
    for kernel_size, kernel in smoothing.GAUSSIAN_KERNELS.items():
        np.testing.assert_allclose(kernel, binomial_gaussian_kernel(kernel_size), atol=1e-7)


def test_laplacian_and_unsharp_match_reference_on_impulse():
    image = np.zeros((9, 9), dtype=np.uint8)
    image[4, 4] = 120
    for connectivity in (4, 8):
        np.testing.assert_array_equal(
            sharpening.laplacian_sharpening(image, 1.0, connectivity),
            reference_laplacian_sharpening(image, 1.0, connectivity),
        )
    expected_unsharp = reference_unsharp_masking(image, 1.2, 5, 1.1)
    actual_unsharp = sharpening.unsharp_masking(image, 1.2, 5, 1.1)
    assert np.abs(actual_unsharp.astype(int) - expected_unsharp.astype(int)).max() <= 1


def test_sobel_sharpening_matches_reference_on_vertical_edge():
    image = np.zeros((7, 7), dtype=np.uint8)
    image[:, 3:] = 200
    expected = reference_gradient_sharpen(image, SOBEL_X, SOBEL_Y, 1.0)
    actual = sharpening.sobel_sharpening(image)
    assert np.abs(actual.astype(int) - expected.astype(int)).max() <= 1
