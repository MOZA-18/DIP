"""Unit and mathematical tests for ``src/algorithms/sharpening.py`` (Module 8).

Every public sharpening function is checked against the independent, loop-based
convolution references in ``tests/reference_impl.py``.  The production code
quantises with ``np.clip(..., 0, 255).astype(np.uint8)`` (truncation), so the
comparisons allow at most one grey level of difference where float32/float64
rounding can matter.
"""

from __future__ import annotations

import numpy as np
import pytest

from reference_impl import (
    PREWITT_X,
    PREWITT_Y,
    SOBEL_X,
    SOBEL_Y,
    reference_gradient_sharpen,
    reference_high_boost,
    reference_laplacian_sharpening,
    reference_unsharp_masking,
)
from src.algorithms import sharpening


FUNCTIONS = [
    sharpening.laplacian_sharpening,
    sharpening.unsharp_masking,
    sharpening.high_boost_filtering,
    sharpening.sobel_sharpening,
    sharpening.prewitt_sharpening,
]


def _impulse(size: int = 5, value: int = 100) -> np.ndarray:
    image = np.zeros((size, size), dtype=np.uint8)
    image[size // 2, size // 2] = value
    return image


def _assert_close(actual: np.ndarray, expected: np.ndarray, tolerance: int = 1) -> None:
    assert actual.shape == expected.shape
    assert actual.dtype == np.uint8
    assert np.abs(actual.astype(int) - expected.astype(int)).max() <= tolerance


# ---------------------------------------------------------------------------
# Common contracts
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("function", FUNCTIONS)
def test_sharpening_preserves_shape_dtype_and_input(function, gray_image, rgb_image):
    for image in (gray_image, rgb_image):
        before = image.copy()
        result = function(image)
        assert result.shape == image.shape
        assert result.dtype == np.uint8
        np.testing.assert_array_equal(image, before)


@pytest.mark.parametrize("function", FUNCTIONS)
@pytest.mark.parametrize("shape", [(1, 1), (1, 5), (2, 2), (3, 3)])
def test_sharpening_handles_small_images(function, shape):
    image = np.arange(np.prod(shape), dtype=np.uint8).reshape(shape)
    result = function(image)
    assert result.shape == shape
    assert result.dtype == np.uint8


@pytest.mark.parametrize("function", FUNCTIONS)
@pytest.mark.parametrize(
    "image",
    [
        [[0, 1], [2, 3]],
        np.zeros((2, 2), dtype=np.float32),
        np.zeros((0, 0), dtype=np.uint8),
        np.zeros((2, 2, 1), dtype=np.uint8),
        np.zeros((2, 2, 4), dtype=np.uint8),
        np.zeros((4,), dtype=np.uint8),
    ],
)
def test_sharpening_rejects_invalid_images(function, image):
    with pytest.raises((TypeError, ValueError)):
        function(image)


# ---------------------------------------------------------------------------
# Laplacian sharpening
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("connectivity", [4, 8])
def test_laplacian_impulse_matches_reference(connectivity):
    image = _impulse()
    expected = reference_laplacian_sharpening(image, alpha=1.0, connectivity=connectivity)
    _assert_close(
        sharpening.laplacian_sharpening(image, alpha=1.0, connectivity=connectivity),
        expected,
        tolerance=0,
    )


def test_laplacian_constant_image_is_unchanged():
    image = np.full((7, 9), 77, dtype=np.uint8)
    np.testing.assert_array_equal(sharpening.laplacian_sharpening(image), image)


def test_laplacian_alpha_scales_the_laplacian_term():
    image = _impulse(7, 120)
    weak = reference_laplacian_sharpening(image, alpha=0.5, connectivity=4)
    strong = reference_laplacian_sharpening(image, alpha=2.0, connectivity=4)
    _assert_close(sharpening.laplacian_sharpening(image, alpha=0.5), weak, tolerance=1)
    _assert_close(sharpening.laplacian_sharpening(image, alpha=2.0), strong, tolerance=1)


def test_laplacian_connectivity_4_and_8_differ_on_an_impulse():
    image = _impulse(5, 10)
    result4 = sharpening.laplacian_sharpening(image, 1.0, 4)
    result8 = sharpening.laplacian_sharpening(image, 1.0, 8)
    assert not np.array_equal(result4, result8)
    assert result4[2, 2] == 50
    assert result8[2, 2] == 90


@pytest.mark.parametrize("connectivity", [0, 3, 5, -1, "4"])
def test_laplacian_rejects_invalid_connectivity(connectivity):
    with pytest.raises((TypeError, ValueError)):
        sharpening.laplacian_sharpening(_impulse(), connectivity=connectivity)


@pytest.mark.parametrize("alpha", [0, -1, -0.5, np.nan, np.inf, -np.inf])
def test_laplacian_rejects_invalid_alpha(alpha):
    with pytest.raises(ValueError):
        sharpening.laplacian_sharpening(_impulse(), alpha=alpha)


# ---------------------------------------------------------------------------
# Unsharp masking
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("kernel_size", [3, 5, 7])
def test_unsharp_masking_matches_reference(kernel_size):
    image = _impulse(9, 120)
    expected = reference_unsharp_masking(image, amount=1.2, kernel_size=kernel_size, sigma=1.1)
    _assert_close(
        sharpening.unsharp_masking(image, amount=1.2, kernel_size=kernel_size, sigma=1.1),
        expected,
        tolerance=1,
    )


def test_unsharp_masking_constant_image_is_unchanged():
    image = np.full((7, 9), 100, dtype=np.uint8)
    np.testing.assert_array_equal(sharpening.unsharp_masking(image), image)


def test_unsharp_masking_constant_image_quantisation_is_at_most_one_level():
    # For some constants float32 rounding makes I - blur slightly negative and
    # the final truncation can lose one grey level.  This is a documented
    # quantisation limitation (BUG-14), not an unsharp-mask formula error.
    image = np.full((7, 9), 77, dtype=np.uint8)
    result = sharpening.unsharp_masking(image)
    assert np.abs(result.astype(int) - image.astype(int)).max() <= 1


def test_unsharp_masking_amount_increases_deviation():
    image = _impulse(9, 120)
    weak = sharpening.unsharp_masking(image, amount=0.5)
    strong = sharpening.unsharp_masking(image, amount=2.0)
    assert strong[4, 4] >= weak[4, 4]


@pytest.mark.parametrize("amount", [0, -1, -0.5, np.nan, np.inf, -np.inf])
def test_unsharp_masking_rejects_invalid_amount(amount):
    with pytest.raises(ValueError):
        sharpening.unsharp_masking(_impulse(), amount=amount)


@pytest.mark.parametrize("kernel_size", [0, 2, 4, 6, -3, 3.0])
def test_unsharp_masking_rejects_invalid_kernel_size(kernel_size):
    with pytest.raises((TypeError, ValueError)):
        sharpening.unsharp_masking(_impulse(), kernel_size=kernel_size)


@pytest.mark.parametrize("sigma", [0, -1, -0.5, np.nan, np.inf, -np.inf])
def test_unsharp_masking_rejects_invalid_sigma(sigma):
    with pytest.raises(ValueError):
        sharpening.unsharp_masking(_impulse(), sigma=sigma)


# ---------------------------------------------------------------------------
# High-boost filtering
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("boost", [1.0, 1.5, 2.0])
def test_high_boost_matches_reference(boost):
    image = _impulse(9, 120)
    expected = reference_high_boost(image, boost=boost, kernel_size=5, sigma=1.0)
    _assert_close(
        sharpening.high_boost_filtering(image, boost=boost, kernel_size=5, sigma=1.0),
        expected,
        tolerance=1,
    )


def test_high_boost_constant_image_follows_A_times_I_minus_blur():
    image = np.full((5, 5), 100, dtype=np.uint8)
    # A*I - blur(I) = A*c - c = (A-1)*c for a constant image.
    result = sharpening.high_boost_filtering(image, boost=1.5)
    np.testing.assert_array_equal(result, np.full((5, 5), 50, dtype=np.uint8))


def test_high_boost_with_boost_one_is_original_minus_blurred():
    image = _impulse(9, 120)
    expected = reference_high_boost(image, boost=1.0, kernel_size=5, sigma=1.0)
    _assert_close(sharpening.high_boost_filtering(image, boost=1.0), expected, tolerance=1)


@pytest.mark.parametrize("boost", [0, 0.5, -1, np.nan, np.inf, -np.inf])
def test_high_boost_rejects_invalid_boost(boost):
    with pytest.raises(ValueError):
        sharpening.high_boost_filtering(_impulse(), boost=boost)


@pytest.mark.parametrize("kernel_size", [0, 2, 4, 6, -3, 3.0])
def test_high_boost_rejects_invalid_kernel_size(kernel_size):
    with pytest.raises((TypeError, ValueError)):
        sharpening.high_boost_filtering(_impulse(), kernel_size=kernel_size)


@pytest.mark.parametrize("sigma", [0, -1, -0.5, np.nan, np.inf, -np.inf])
def test_high_boost_rejects_invalid_sigma(sigma):
    with pytest.raises(ValueError):
        sharpening.high_boost_filtering(_impulse(), sigma=sigma)


# ---------------------------------------------------------------------------
# Sobel and Prewitt sharpening
# ---------------------------------------------------------------------------


def test_sobel_matches_reference_on_a_vertical_edge():
    image = np.zeros((7, 7), dtype=np.uint8)
    image[:, 3:] = 200
    expected = reference_gradient_sharpen(image, SOBEL_X, SOBEL_Y, strength=1.0)
    _assert_close(sharpening.sobel_sharpening(image), expected, tolerance=1)


def test_prewitt_matches_reference_on_a_vertical_edge():
    image = np.zeros((7, 7), dtype=np.uint8)
    image[:, 3:] = 200
    expected = reference_gradient_sharpen(image, PREWITT_X, PREWITT_Y, strength=1.0)
    _assert_close(sharpening.prewitt_sharpening(image), expected, tolerance=1)


def test_sobel_and_prewitt_constant_image_is_unchanged():
    image = np.full((7, 9), 77, dtype=np.uint8)
    np.testing.assert_array_equal(sharpening.sobel_sharpening(image), image)
    np.testing.assert_array_equal(sharpening.prewitt_sharpening(image), image)


def test_sobel_and_prewitt_respond_to_edges():
    image = np.zeros((7, 7), dtype=np.uint8)
    image[:, 3:] = 200
    sobel = sharpening.sobel_sharpening(image)
    prewitt = sharpening.prewitt_sharpening(image)
    # Away from the edge the gradient is zero; on the edge the result is brighter.
    assert sobel[3, 0] == 0
    assert prewitt[3, 0] == 0
    assert sobel[3, 3] > image[3, 3]
    assert prewitt[3, 3] > image[3, 3]


@pytest.mark.parametrize("function", [sharpening.sobel_sharpening, sharpening.prewitt_sharpening])
@pytest.mark.parametrize("strength", [0, -1, -0.5, np.nan, np.inf, -np.inf])
def test_gradient_sharpening_rejects_invalid_strength(function, strength):
    with pytest.raises(ValueError):
        function(_impulse(), strength=strength)


@pytest.mark.parametrize("function", [sharpening.sobel_sharpening, sharpening.prewitt_sharpening])
def test_gradient_sharpening_strength_scales_result(function):
    image = np.zeros((7, 7), dtype=np.uint8)
    image[:, 3:] = 100
    weak = function(image, strength=0.5)
    strong = function(image, strength=2.0)
    assert np.abs(strong.astype(int) - image.astype(int)).max() > np.abs(
        weak.astype(int) - image.astype(int)
    ).max()
