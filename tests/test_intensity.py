"""Unit tests for ``src/algorithms/intensity.py`` (Module 4).

Expected values are derived from the documented equations, not copied from the
implementation.  A tolerance of one grey level is used where the implementation
truncates a floating-point result when casting to ``uint8``.
"""

from __future__ import annotations

import numpy as np
import pytest

from src.algorithms import intensity


# ---------------------------------------------------------------------------
# Image negative: s = 255 - r
# ---------------------------------------------------------------------------


def test_negative_grayscale_exact():
    image = np.array([[0, 1, 127, 128, 254, 255]], dtype=np.uint8)
    expected = np.array([[255, 254, 128, 127, 1, 0]], dtype=np.uint8)
    np.testing.assert_array_equal(intensity.negative(image), expected)


def test_negative_is_involution(gray_image):
    once = intensity.negative(gray_image)
    twice = intensity.negative(once)
    np.testing.assert_array_equal(twice, gray_image)


def test_negative_preserves_shape_dtype_and_input(gray_image):
    before = gray_image.copy()
    result = intensity.negative(gray_image)
    assert result.shape == gray_image.shape
    assert result.dtype == np.uint8
    np.testing.assert_array_equal(gray_image, before)


def test_negative_rgb_preserves_shape_dtype(rgb_image):
    result = intensity.negative(rgb_image)
    assert result.shape == rgb_image.shape
    assert result.dtype == np.uint8


def test_negative_rgb_neutral_pixels_invert_exactly():
    values = np.array([0, 64, 128, 200, 255], dtype=np.uint8)
    neutral = np.repeat(values[:, None, None], 3, axis=2)  # (5, 1, 3)
    result = intensity.negative(neutral)
    expected = np.repeat((255 - values)[:, None, None], 3, axis=2)
    assert np.abs(result.astype(int) - expected.astype(int)).max() <= 1


def test_negative_bgr_neutral_pixels_invert():
    neutral_bgr = np.array([[[30, 30, 30]]], dtype=np.uint8)
    result = intensity.negative(neutral_bgr, color_order="BGR")
    assert result.shape == neutral_bgr.shape
    assert result.dtype == np.uint8
    # A neutral BGR pixel is still neutral; each channel should be complemented
    assert np.abs(result.astype(int) - (255 - neutral_bgr.astype(int))).max() <= 1


# ---------------------------------------------------------------------------
# Logarithmic transform: s = 255 / ln(256) * ln(1 + r)
# ---------------------------------------------------------------------------


def test_log_transform_endpoints():
    image = np.array([[0, 255]], dtype=np.uint8)
    result = intensity.log_transform(image)
    np.testing.assert_array_equal(result, np.array([[0, 255]], dtype=np.uint8))


def test_log_transform_matches_formula(gray_image):
    c = 255.0 / np.log1p(255.0)
    expected = c * np.log1p(gray_image.astype(np.float64))
    result = intensity.log_transform(gray_image).astype(np.float64)
    assert np.abs(result - expected).max() <= 1.0


def test_log_transform_is_monotonic_non_decreasing():
    ramp = np.arange(256, dtype=np.uint8).reshape(16, 16)
    result = intensity.log_transform(ramp).astype(int)
    assert np.all(np.diff(result.ravel()) >= 0)


def test_log_transform_boosts_dark_pixels():
    image = np.array([[10, 100, 200]], dtype=np.uint8)
    result = intensity.log_transform(image).astype(int)
    assert result[0, 0] > image[0, 0]
    assert result[0, 1] > image[0, 1]
    assert result[0, 2] > image[0, 2]


# ---------------------------------------------------------------------------
# Power-law / gamma: s = 255 * (r / 255) ** gamma
# ---------------------------------------------------------------------------


def test_gamma_one_is_identity(gray_image):
    np.testing.assert_array_equal(intensity.gamma_correction(gray_image, 1.0), gray_image)


def test_gamma_matches_formula(gray_image):
    for gamma in (0.25, 0.5, 2.0, 3.0):
        expected = 255.0 * (gray_image.astype(np.float64) / 255.0) ** gamma
        result = intensity.gamma_correction(gray_image, gamma).astype(np.float64)
        assert np.abs(result - expected).max() <= 1.0


def test_gamma_below_one_brightens():
    image = np.array([[0, 32, 64, 128, 192, 255]], dtype=np.uint8)
    result = intensity.gamma_correction(image, 0.5).astype(int)
    assert np.all(result >= image.astype(int))
    assert result[0, 1] > image[0, 1]


def test_gamma_above_one_darkens():
    image = np.array([[0, 32, 64, 128, 192, 255]], dtype=np.uint8)
    result = intensity.gamma_correction(image, 2.0).astype(int)
    assert np.all(result <= image.astype(int))
    assert result[0, 1] < image[0, 1]


def test_gamma_endpoints_fixed():
    image = np.array([[0, 255]], dtype=np.uint8)
    for gamma in (0.25, 0.5, 2.0, 4.0):
        result = intensity.gamma_correction(image, gamma)
        np.testing.assert_array_equal(result, image)


@pytest.mark.parametrize("gamma", [0, -1, -0.5, np.nan, np.inf, -np.inf, True, "2"])
def test_gamma_rejects_invalid_values(gamma):
    image = np.zeros((2, 2), dtype=np.uint8)
    with pytest.raises(ValueError):
        intensity.gamma_correction(image, gamma)


# ---------------------------------------------------------------------------
# Piecewise-linear contrast stretching
# ---------------------------------------------------------------------------


def test_contrast_stretch_identity_when_control_points_are_corners():
    image = np.arange(256, dtype=np.uint8).reshape(16, 16)
    result = intensity.contrast_stretching(image, r1=0, r2=255, s1=0, s2=255)
    np.testing.assert_array_equal(result, image)


def test_contrast_stretch_piecewise_formula():
    image = np.array([[0, 25, 50, 51, 125, 200, 201, 255]], dtype=np.uint8)
    r1, r2, s1, s2 = 50.0, 200.0, 30.0, 220.0
    values = image.astype(np.float64)
    expected = np.empty_like(values)
    expected[values <= r1] = (s1 / r1) * values[values <= r1]
    middle = (values > r1) & (values <= r2)
    expected[middle] = s1 + ((s2 - s1) / (r2 - r1)) * (values[middle] - r1)
    expected[values > r2] = s2 + ((255 - s2) / (255 - r2)) * (values[values > r2] - r2)

    result = intensity.contrast_stretching(image, r1, r2, s1, s2).astype(np.float64)
    assert np.abs(result - expected).max() <= 1.0


def test_contrast_stretch_is_continuous_at_control_points():
    r1, r2, s1, s2 = 50, 200, 30, 220
    image = np.array([[r1, r2]], dtype=np.uint8)
    result = intensity.contrast_stretching(image, r1, r2, s1, s2)
    assert abs(int(result[0, 0]) - s1) <= 1
    assert abs(int(result[0, 1]) - s2) <= 1


def test_contrast_stretch_is_monotonic():
    image = np.arange(256, dtype=np.uint8).reshape(16, 16)
    result = intensity.contrast_stretching(image, 40, 210, 10, 240).astype(int)
    assert np.all(np.diff(result.ravel()) >= 0)


def test_contrast_stretch_degenerate_r1_zero_and_r2_255():
    image = np.array([[0, 1, 254, 255]], dtype=np.uint8)
    result = intensity.contrast_stretching(image, r1=0, r2=255, s1=10, s2=240)
    # At r=0 the first segment collapses to s1; at r=255 the last collapses to s2.
    assert int(result[0, 0]) == 10
    assert int(result[0, 3]) == 240


@pytest.mark.parametrize(
    "r1,r2,s1,s2",
    [
        (200, 50, 0, 255),   # r1 >= r2
        (50, 50, 0, 255),    # r1 == r2
        (-1, 200, 0, 255),   # r1 out of range
        (0, 256, 0, 255),    # r2 out of range
        (50, 200, 255, 0),   # s1 > s2
        (50, 200, -1, 255),  # s1 out of range
        (50, 200, 0, 256),   # s2 out of range
        (np.nan, 200, 0, 255),
        (50, np.inf, 0, 255),
        (True, 200, 0, 255),
        ("50", 200, 0, 255),
    ],
)
def test_contrast_stretch_rejects_invalid_control_points(r1, r2, s1, s2):
    image = np.zeros((2, 2), dtype=np.uint8)
    with pytest.raises(ValueError):
        intensity.contrast_stretching(image, r1, r2, s1, s2)


# ---------------------------------------------------------------------------
# Common validation in apply_to_luminance
# ---------------------------------------------------------------------------


def test_rejects_non_numpy_input():
    with pytest.raises(TypeError):
        intensity.negative([[0, 1], [2, 3]])


def test_rejects_non_uint8_dtype():
    with pytest.raises(TypeError):
        intensity.negative(np.zeros((2, 2), dtype=np.float32))
    with pytest.raises(TypeError):
        intensity.negative(np.zeros((2, 2), dtype=np.int32))


def test_rejects_empty_image():
    with pytest.raises(ValueError):
        intensity.negative(np.zeros((0, 0), dtype=np.uint8))


@pytest.mark.parametrize("shape", [(2, 2, 1), (2, 2, 2), (2, 2, 4), (4,)])
def test_rejects_invalid_shapes(shape):
    with pytest.raises(ValueError):
        intensity.negative(np.zeros(shape, dtype=np.uint8))


def test_rejects_invalid_color_order():
    image = np.zeros((2, 2, 3), dtype=np.uint8)
    with pytest.raises(ValueError):
        intensity.negative(image, color_order="HSV")


def test_does_not_mutate_rgb_input(rgb_image):
    before = rgb_image.copy()
    intensity.gamma_correction(rgb_image, 0.7)
    intensity.log_transform(rgb_image)
    intensity.contrast_stretching(rgb_image)
    np.testing.assert_array_equal(rgb_image, before)


# ---------------------------------------------------------------------------
# Direct tests for the public helper functions
# ---------------------------------------------------------------------------


def test_apply_to_luminance_custom_transform_on_grayscale():
    image = np.array([[0, 10, 200]], dtype=np.uint8)
    result = intensity.apply_to_luminance(image, lambda values: values * 2)
    np.testing.assert_array_equal(result, np.array([[0, 20, 255]], dtype=np.uint8))


def test_apply_to_luminance_custom_transform_on_neutral_rgb():
    image = np.full((2, 3, 3), 50, dtype=np.uint8)
    result = intensity.apply_to_luminance(image, lambda values: values + 25)
    np.testing.assert_array_equal(result, np.full((2, 3, 3), 75, dtype=np.uint8))


@pytest.mark.parametrize(
    "value,expected",
    [
        (0, True),
        (1.5, True),
        (np.float32(2.5), True),
        (np.int64(3), True),
        (True, False),
        (np.bool_(False), False),
        (np.nan, False),
        (np.inf, False),
        ("1", False),
        (None, False),
    ],
)
def test_is_valid_number(value, expected):
    assert bool(intensity.is_valid_number(value)) is expected
