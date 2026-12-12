"""Unit and edge-case tests for ``src/algorithms/histogram.py`` (Module 6).

The expected values are derived from the mathematical definitions in
``docs/math/formulas.md``.  For the linear parts (histogram counts, CDF,
equalisation LUT and CDF matching) the checks are repeated against the
independent reference implementations in ``tests/reference_impl.py``.

CLAHE is tested through its documented public properties (shape/dtype, input
immutability, one-tile equivalence with global equalisation when clipping is
disabled, small images, parameter validation and constant-image behaviour).
The constant-image behaviour is a documented limitation, not a claimed ideal
result; see ``docs/qa/bug-report.md`` BUG-13.
"""

from __future__ import annotations

import numpy as np
import pytest

from reference_impl import (
    bt601_luminance_uint8,
    reference_histogram_equalization,
    reference_histogram_matching,
)
from src.algorithms import histogram


# ---------------------------------------------------------------------------
# compute_histogram
# ---------------------------------------------------------------------------


def test_compute_histogram_known_counts_and_cdf():
    image = np.array([[0, 0, 1, 2]], dtype=np.uint8)
    hist, cdf = histogram.compute_histogram(image)

    assert hist.shape == (256,)
    assert cdf.shape == (256,)
    assert hist.dtype == np.int64
    assert cdf.dtype == np.float32
    assert int(hist.sum()) == image.size
    np.testing.assert_array_equal(hist[:4], np.array([2, 1, 1, 0]))
    np.testing.assert_allclose(cdf[:4], np.array([0.5, 0.75, 1.0, 1.0]), rtol=0, atol=1e-6)
    assert cdf[-1] == pytest.approx(1.0)


def test_compute_histogram_cdf_is_non_decreasing_and_normalised(gray_image):
    hist, cdf = histogram.compute_histogram(gray_image)

    assert np.all(np.diff(cdf) >= 0)
    assert cdf[-1] == pytest.approx(1.0)
    assert cdf[0] == pytest.approx(hist[0] / gray_image.size)


def test_compute_histogram_rgb_uses_rounded_bt601_luminance(rgb_image):
    hist, _ = histogram.compute_histogram(rgb_image)
    expected = np.bincount(bt601_luminance_uint8(rgb_image).ravel(), minlength=256)
    np.testing.assert_array_equal(hist, expected)


def test_compute_histogram_does_not_mutate_input(gray_image, rgb_image):
    gray_before = gray_image.copy()
    rgb_before = rgb_image.copy()
    histogram.compute_histogram(gray_image)
    histogram.compute_histogram(rgb_image)
    np.testing.assert_array_equal(gray_image, gray_before)
    np.testing.assert_array_equal(rgb_image, rgb_before)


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
def test_compute_histogram_rejects_invalid_image(image):
    with pytest.raises(ValueError):
        histogram.compute_histogram(image)


# ---------------------------------------------------------------------------
# histogram_equalization
# ---------------------------------------------------------------------------


def test_histogram_equalization_known_value():
    image = np.array([[0, 0, 1, 2]], dtype=np.uint8)
    expected = reference_histogram_equalization(image)
    result = histogram.histogram_equalization(image)
    np.testing.assert_array_equal(result, expected)
    np.testing.assert_array_equal(result, np.array([[0, 0, 128, 255]], dtype=np.uint8))


def test_histogram_equalization_full_ramp_is_identity():
    ramp = np.arange(256, dtype=np.uint8).reshape(16, 16)
    np.testing.assert_array_equal(histogram.histogram_equalization(ramp), ramp)


def test_histogram_equalization_constant_image_is_unchanged():
    image = np.full((8, 9), 42, dtype=np.uint8)
    np.testing.assert_array_equal(histogram.histogram_equalization(image), image)


def test_histogram_equalization_matches_independent_reference_on_random_images():
    rng = np.random.default_rng(2026)
    for _ in range(10):
        image = rng.integers(0, 256, size=(11, 13), dtype=np.uint8)
        np.testing.assert_array_equal(
            histogram.histogram_equalization(image),
            reference_histogram_equalization(image),
        )


def test_histogram_equalization_preserves_shape_dtype_and_input(gray_image, rgb_image):
    for image in (gray_image, rgb_image):
        before = image.copy()
        result = histogram.histogram_equalization(image)
        assert result.shape == image.shape
        assert result.dtype == np.uint8
        np.testing.assert_array_equal(image, before)


def test_histogram_equalization_rgb_neutral_matches_grayscale():
    values = np.array([[0, 0, 1, 2], [2, 4, 4, 7]], dtype=np.uint8)
    neutral = np.repeat(values[..., None], 3, axis=2)
    gray_result = histogram.histogram_equalization(values)
    rgb_result = histogram.histogram_equalization(neutral)
    np.testing.assert_array_equal(rgb_result[..., 0], gray_result)
    np.testing.assert_array_equal(rgb_result[..., 1], gray_result)
    np.testing.assert_array_equal(rgb_result[..., 2], gray_result)


def test_histogram_equalization_is_monotonic_on_ramp():
    ramp = np.arange(256, dtype=np.uint8).reshape(16, 16)
    result = histogram.histogram_equalization(ramp).astype(int)
    assert np.all(np.diff(result.ravel()) >= 0)


# ---------------------------------------------------------------------------
# histogram_matching
# ---------------------------------------------------------------------------


def test_histogram_matching_ramp_to_ramp_shifts_levels():
    source = np.array([[0, 1, 2, 3]], dtype=np.uint8)
    reference = np.array([[10, 11, 12, 13]], dtype=np.uint8)
    expected = np.array([[10, 11, 12, 13]], dtype=np.uint8)
    np.testing.assert_array_equal(histogram.histogram_matching(source, reference), expected)


def test_histogram_matching_bimodal_shifts_levels():
    source = np.array([[10, 10, 200, 200]], dtype=np.uint8)
    reference = np.array([[50, 50, 250, 250]], dtype=np.uint8)
    expected = np.array([[50, 50, 250, 250]], dtype=np.uint8)
    np.testing.assert_array_equal(histogram.histogram_matching(source, reference), expected)


def test_histogram_matching_constant_source_maps_to_reference_maximum():
    source = np.full((4, 4), 5, dtype=np.uint8)
    reference = np.full((4, 4), 200, dtype=np.uint8)
    result = histogram.histogram_matching(source, reference)
    np.testing.assert_array_equal(result, np.full((4, 4), 200, dtype=np.uint8))


def test_histogram_matching_matches_independent_reference_on_random_images():
    rng = np.random.default_rng(4242)
    for _ in range(8):
        source = rng.integers(0, 256, size=(9, 11), dtype=np.uint8)
        reference = rng.integers(0, 256, size=(7, 13), dtype=np.uint8)
        np.testing.assert_array_equal(
            histogram.histogram_matching(source, reference),
            reference_histogram_matching(source, reference),
        )


def test_histogram_matching_preserves_shape_dtype_and_input(gray_image, rgb_image):
    for image in (gray_image, rgb_image):
        before = image.copy()
        result = histogram.histogram_matching(image, image)
        assert result.shape == image.shape
        assert result.dtype == np.uint8
        np.testing.assert_array_equal(image, before)


def test_histogram_matching_rgb_neutral_matches_grayscale():
    source = np.array([[0, 0, 1, 2], [2, 4, 4, 7]], dtype=np.uint8)
    reference = np.array([[10, 10, 40, 90], [90, 120, 120, 250]], dtype=np.uint8)
    source_rgb = np.repeat(source[..., None], 3, axis=2)
    reference_rgb = np.repeat(reference[..., None], 3, axis=2)
    gray_result = histogram.histogram_matching(source, reference)
    rgb_result = histogram.histogram_matching(source_rgb, reference_rgb)
    np.testing.assert_array_equal(rgb_result[..., 0], gray_result)
    np.testing.assert_array_equal(rgb_result[..., 1], gray_result)
    np.testing.assert_array_equal(rgb_result[..., 2], gray_result)


@pytest.mark.parametrize(
    "source,reference",
    [
        ([[0, 1]], np.zeros((2, 2), np.uint8)),
        (np.zeros((2, 2), np.float32), np.zeros((2, 2), np.uint8)),
        (np.zeros((0, 0), np.uint8), np.zeros((2, 2), np.uint8)),
        (np.zeros((2, 2), np.uint8), [[0, 1]]),
    ],
)
def test_histogram_matching_rejects_invalid_images(source, reference):
    with pytest.raises(ValueError):
        histogram.histogram_matching(source, reference)


# ---------------------------------------------------------------------------
# clahe
# ---------------------------------------------------------------------------


def test_clahe_one_tile_with_high_clip_limit_equals_global_equalization():
    rng = np.random.default_rng(7)
    image = rng.integers(0, 256, size=(16, 20), dtype=np.uint8)
    clahe_result = histogram.clahe(image, clip_limit=1000.0, tile_grid_size=(1, 1))
    equalized = histogram.histogram_equalization(image)
    np.testing.assert_array_equal(clahe_result, equalized)


@pytest.mark.xfail(
    strict=True,
    reason=(
        "BUG-13: CLAHE clip-limit redistribution spreads a constant tile "
        "histogram and maps a uniform region to an extreme value instead of "
        "leaving it unchanged."
    ),
)
def test_clahe_constant_image_is_unchanged():
    image = np.full((16, 16), 42, dtype=np.uint8)
    np.testing.assert_array_equal(histogram.clahe(image, 2.0, (8, 8)), image)


def test_clahe_constant_image_with_single_pixel_tiles_is_unchanged():
    # When each tile contains one pixel there is no excess to redistribute.
    image = np.full((8, 8), 42, dtype=np.uint8)
    np.testing.assert_array_equal(histogram.clahe(image, 2.0, (8, 8)), image)


def test_clahe_large_clip_limit_preserves_uniform_image():
    image = np.full((16, 16), 42, dtype=np.uint8)
    np.testing.assert_array_equal(histogram.clahe(image, 1000.0, (4, 4)), image)


def test_clahe_output_shape_dtype_and_input(gray_image, rgb_image):
    for image in (gray_image, rgb_image):
        before = image.copy()
        result = histogram.clahe(image)
        assert result.shape == image.shape
        assert result.dtype == np.uint8
        np.testing.assert_array_equal(image, before)


@pytest.mark.parametrize("shape", [(1, 1), (1, 5), (2, 2), (3, 5), (16, 16)])
def test_clahe_small_and_odd_sized_images(shape):
    rng = np.random.default_rng(sum(shape))
    image = rng.integers(0, 256, size=shape, dtype=np.uint8)
    result = histogram.clahe(image)
    assert result.shape == shape
    assert result.dtype == np.uint8


def test_clahe_tile_grid_larger_than_image_is_clamped():
    image = np.arange(12, dtype=np.uint8).reshape(3, 4)
    result = histogram.clahe(image, tile_grid_size=(99, 99))
    assert result.shape == image.shape
    assert result.dtype == np.uint8


@pytest.mark.parametrize("clip_limit", [0, -1, -0.5, np.nan, np.inf, -np.inf, True, "2"])
def test_clahe_rejects_invalid_clip_limit(clip_limit):
    image = np.zeros((4, 4), dtype=np.uint8)
    with pytest.raises(ValueError):
        histogram.clahe(image, clip_limit=clip_limit)


@pytest.mark.parametrize(
    "tile_grid_size",
    [(0, 8), (8, 0), (-1, 8), (8,), (8, 8, 8), (8.0, 8), (True, 8), "8,8"],
)
def test_clahe_rejects_invalid_tile_grid(tile_grid_size):
    image = np.zeros((8, 8), dtype=np.uint8)
    with pytest.raises(ValueError):
        histogram.clahe(image, tile_grid_size=tile_grid_size)


@pytest.mark.parametrize(
    "image",
    [
        [[0, 1], [2, 3]],
        np.zeros((2, 2), dtype=np.float32),
        np.zeros((0, 0), dtype=np.uint8),
        np.zeros((2, 2, 1), dtype=np.uint8),
        np.zeros((4,), dtype=np.uint8),
    ],
)
def test_clahe_rejects_invalid_image(image):
    with pytest.raises(ValueError):
        histogram.clahe(image)


def test_clahe_is_not_a_noop_on_a_non_uniform_image():
    image = np.zeros((16, 16), dtype=np.uint8)
    image[:, 8:] = 200
    result = histogram.clahe(image, 2.0, (4, 4))
    assert not np.array_equal(result, image)
    assert result.dtype == np.uint8
