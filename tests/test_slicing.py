"""Unit and QA tests for ``src/algorithms/slicing.py`` (Task 5 / Member 5).

Covers all six public functions implemented in ``slicing.py``:
- ``intensity_slice`` (binary and background-preserving modes)
- ``extract_bit_plane`` (planes 0..7)
- ``reconstruct_from_planes`` (subset, empty, full 8-plane identity)
- ``global_threshold`` (strict inequality r > T)
- ``otsu_threshold`` (automatic between-class variance maximization)
- ``adaptive_threshold`` (local neighborhood mean via 2D integral image)

Expected outputs are computed independently from the mathematical definitions
using small deterministic NumPy arrays and reference implementations in
``tests/reference_impl.py``.
"""

from __future__ import annotations

import numpy as np
import pytest

from reference_impl import (
    bt601_luminance,
    brute_force_otsu_threshold,
    naive_adaptive_threshold,
)
from src.algorithms import slicing


ALL_SHAPES_GRAY = [(1, 1), (1, 6), (6, 1), (3, 5)]
ALL_SHAPES_RGB = [(1, 1, 3), (1, 5, 3), (5, 1, 3), (3, 4, 3)]


# ---------------------------------------------------------------------------
# 1. Intensity (gray-level) slicing: intensity_slice
# ---------------------------------------------------------------------------


def test_intensity_slice_binary_inclusive_bounds():
    image = np.array([[99, 100, 125, 150, 151]], dtype=np.uint8)
    expected = np.array([[0, 255, 255, 255, 0]], dtype=np.uint8)
    # Default mode is "binary"
    np.testing.assert_array_equal(slicing.intensity_slice(image, 100, 150), expected)
    np.testing.assert_array_equal(
        slicing.intensity_slice(image, 100, 150, mode="binary"), expected
    )


def test_intensity_slice_preserve_keeps_outside_pixels():
    image = np.array([[99, 100, 125, 150, 151]], dtype=np.uint8)
    expected = np.array([[99, 255, 255, 255, 151]], dtype=np.uint8)
    result = slicing.intensity_slice(image, 100, 150, mode="preserve")
    np.testing.assert_array_equal(result, expected)


@pytest.mark.parametrize(
    "lower,upper,expected_binary,expected_preserve",
    [
        (0, 0, [[255, 0, 0, 0]], [[255, 1, 128, 255]]),
        (255, 255, [[0, 0, 0, 255]], [[0, 1, 128, 255]]),
        (0, 255, [[255, 255, 255, 255]], [[255, 255, 255, 255]]),
        (128, 128, [[0, 0, 255, 0]], [[0, 1, 255, 255]]),
        (50, 60, [[0, 0, 0, 0]], [[0, 1, 128, 255]]),
    ],
)
def test_intensity_slice_boundary_bands(lower, upper, expected_binary, expected_preserve):
    image = np.array([[0, 1, 128, 255]], dtype=np.uint8)
    np.testing.assert_array_equal(
        slicing.intensity_slice(image, lower, upper, mode="binary"),
        np.array(expected_binary, dtype=np.uint8),
    )
    np.testing.assert_array_equal(
        slicing.intensity_slice(image, lower, upper, mode="preserve"),
        np.array(expected_preserve, dtype=np.uint8),
    )


@pytest.mark.parametrize(
    "call",
    [
        lambda empty: slicing.intensity_slice(empty, 0, 255),
        lambda empty: slicing.extract_bit_plane(empty, 0),
        lambda empty: slicing.reconstruct_from_planes(empty, [7]),
        lambda empty: slicing.global_threshold(empty, 128),
        lambda empty: slicing.otsu_threshold(empty),
        lambda empty: slicing.adaptive_threshold(empty),
    ],
)
def test_all_slicing_functions_reject_empty_image(call):
    empty = np.zeros((0, 0), dtype=np.uint8)
    with pytest.raises(ValueError, match="empty"):
        call(empty)


def test_intensity_slice_accepts_numpy_integer_bounds(gray_image):
    result = slicing.intensity_slice(gray_image, np.int32(50), np.uint8(200), mode="binary")
    expected = slicing.intensity_slice(gray_image, 50, 200, mode="binary")
    np.testing.assert_array_equal(result, expected)


def test_intensity_slice_rgb_uses_single_luminance_decision():
    # Red Y=76.245, Green Y=149.685, Blue Y=29.070, Neutral(128) Y=128.0
    rgb = np.array(
        [[[255, 0, 0], [0, 255, 0], [0, 0, 255], [128, 128, 128]]], dtype=np.uint8
    )
    result = slicing.intensity_slice(rgb, 100, 150, mode="binary")
    expected = np.array(
        [[[0, 0, 0], [255, 255, 255], [0, 0, 0], [255, 255, 255]]], dtype=np.uint8
    )
    np.testing.assert_array_equal(result, expected)


def test_intensity_slice_rgb_preserve_keeps_outside_colour():
    rgb = np.array([[[255, 0, 0], [0, 255, 0], [10, 20, 30]]], dtype=np.uint8)
    result = slicing.intensity_slice(rgb, 100, 150, mode="preserve")
    expected = np.array([[[255, 0, 0], [255, 255, 255], [10, 20, 30]]], dtype=np.uint8)
    np.testing.assert_array_equal(result, expected)


def test_intensity_slice_does_not_mutate_input(gray_image, rgb_image):
    gray_before = gray_image.copy()
    rgb_before = rgb_image.copy()
    for mode in ("binary", "preserve"):
        slicing.intensity_slice(gray_image, 50, 200, mode=mode)
        slicing.intensity_slice(rgb_image, 50, 200, mode=mode)
    np.testing.assert_array_equal(gray_image, gray_before)
    np.testing.assert_array_equal(rgb_image, rgb_before)


@pytest.mark.parametrize("shape", ALL_SHAPES_GRAY + ALL_SHAPES_RGB)
def test_intensity_slice_preserves_dimensions_and_dtype(shape):
    rng = np.random.default_rng(101)
    image = rng.integers(0, 256, size=shape, dtype=np.uint8)
    for mode in ("binary", "preserve"):
        out = slicing.intensity_slice(image, 60, 180, mode=mode)
        assert out.shape == shape
        assert out.dtype == np.uint8


@pytest.mark.parametrize(
    "lower,upper,mode,exc_type",
    [
        (200, 100, "binary", ValueError),
        (-1, 100, "binary", ValueError),
        (0, 256, "binary", ValueError),
        (-5, -1, "binary", ValueError),
        (0, 255, "mask", ValueError),
        (0, 255, "BINARY", ValueError),
        (0, 255, "", ValueError),
        (0.0, 255, "binary", TypeError),
        (0, 255.0, "binary", TypeError),
        (True, 255, "binary", TypeError),
        (0, False, "binary", TypeError),
        ("10", 200, "binary", TypeError),
        (None, 200, "binary", TypeError),
    ],
)
def test_intensity_slice_rejects_invalid_arguments(lower, upper, mode, exc_type):
    image = np.zeros((2, 2), dtype=np.uint8)
    with pytest.raises(exc_type):
        slicing.intensity_slice(image, lower, upper, mode=mode)


# ---------------------------------------------------------------------------
# 2. Bit-plane extraction: extract_bit_plane
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "plane,bit",
    [(0, 1), (1, 0), (2, 1), (3, 0), (4, 1), (5, 1), (6, 0), (7, 1)],
)
def test_extract_bit_plane_known_value(plane, bit):
    # 181 = 128 + 32 + 16 + 4 + 1 = 10110101_2
    image = np.array([[181]], dtype=np.uint8)
    result = slicing.extract_bit_plane(image, plane)
    np.testing.assert_array_equal(result, np.array([[255 * bit]], dtype=np.uint8))


def test_extract_bit_plane_powers_of_two_and_endpoints():
    # Pixels: 0, 1, 2, 4, 8, 16, 32, 64, 128, 255
    powers = np.array([[0, 1, 2, 4, 8, 16, 32, 64, 128, 255]], dtype=np.uint8)
    for k in range(8):
        plane_img = slicing.extract_bit_plane(powers, k)
        assert int(plane_img[0, 0]) == 0
        assert int(plane_img[0, -1]) == 255
        for j in range(8):
            expected = 255 if j == k else 0
            assert int(plane_img[0, j + 1]) == expected


def test_extract_bit_plane_rgb_is_per_channel():
    # R=1 (bit 0), G=2 (bit 1), B=4 (bit 2); second pixel R=128 (bit 7), G=0, B=255
    rgb = np.array([[[1, 2, 4], [128, 0, 255]]], dtype=np.uint8)
    np.testing.assert_array_equal(
        slicing.extract_bit_plane(rgb, 0),
        np.array([[[255, 0, 0], [0, 0, 255]]], dtype=np.uint8),
    )
    np.testing.assert_array_equal(
        slicing.extract_bit_plane(rgb, 2),
        np.array([[[0, 0, 255], [0, 0, 255]]], dtype=np.uint8),
    )
    np.testing.assert_array_equal(
        slicing.extract_bit_plane(rgb, 7),
        np.array([[[0, 0, 0], [255, 0, 255]]], dtype=np.uint8),
    )


def test_extract_bit_plane_returns_only_0_and_255(gray_image, rgb_image):
    for k in range(8):
        for img in (gray_image, rgb_image):
            out = slicing.extract_bit_plane(img, np.int64(k))
            assert out.shape == img.shape
            assert out.dtype == np.uint8
            assert set(np.unique(out)).issubset({0, 255})


@pytest.mark.parametrize("shape", ALL_SHAPES_GRAY + ALL_SHAPES_RGB)
def test_extract_bit_plane_dimensions_and_immutability(shape):
    rng = np.random.default_rng(202)
    image = rng.integers(0, 256, size=shape, dtype=np.uint8)
    before = image.copy()
    out = slicing.extract_bit_plane(image, 4)
    assert out.shape == shape
    assert out.dtype == np.uint8
    np.testing.assert_array_equal(image, before)


@pytest.mark.parametrize(
    "plane,exc_type",
    [
        (-1, ValueError),
        (8, ValueError),
        (255, ValueError),
        (1.0, TypeError),
        (True, TypeError),
        (False, TypeError),
        ("3", TypeError),
        (None, TypeError),
    ],
)
def test_extract_bit_plane_rejects_invalid_plane(plane, exc_type):
    image = np.zeros((2, 2), dtype=np.uint8)
    with pytest.raises(exc_type):
        slicing.extract_bit_plane(image, plane)


# ---------------------------------------------------------------------------
# 3. Bit-plane reconstruction: reconstruct_from_planes
# ---------------------------------------------------------------------------


def test_reconstruct_all_planes_is_identity(rgb_image):
    ramp = np.arange(256, dtype=np.uint8).reshape(16, 16)
    np.testing.assert_array_equal(
        slicing.reconstruct_from_planes(ramp, range(8)), ramp
    )
    np.testing.assert_array_equal(
        slicing.reconstruct_from_planes(rgb_image, [0, 1, 2, 3, 4, 5, 6, 7]),
        rgb_image,
    )


def test_reconstruct_matches_weighted_sum_of_extracted_planes(gray_image, rgb_image):
    # Direct verification of f_hat = sum_{k in P} (s_k / 255) * 2^k
    subsets = [(), (0,), (7,), (7, 6, 5), (0, 2, 4, 6), tuple(range(8))]
    for img in (gray_image, rgb_image):
        for subset in subsets:
            weighted_sum = np.zeros_like(img, dtype=np.uint16)
            for k in subset:
                bk = slicing.extract_bit_plane(img, k).astype(np.uint16) // 255
                weighted_sum += bk * (1 << k)
            reconstructed = slicing.reconstruct_from_planes(img, subset)
            np.testing.assert_array_equal(reconstructed, weighted_sum.astype(np.uint8))


def test_reconstruct_selected_planes_known_value():
    # 181 = 10110101_2; keeping planes {7, 5} -> 128 + 32 = 160
    image = np.array([[0, 181, 255]], dtype=np.uint8)
    expected = np.array([[0, 160, 160]], dtype=np.uint8)
    np.testing.assert_array_equal(
        slicing.reconstruct_from_planes(image, [7, 5]), expected
    )


def test_reconstruct_empty_plane_set_is_zero(gray_image, rgb_image):
    np.testing.assert_array_equal(
        slicing.reconstruct_from_planes(gray_image, []),
        np.zeros_like(gray_image),
    )
    np.testing.assert_array_equal(
        slicing.reconstruct_from_planes(rgb_image, ()),
        np.zeros_like(rgb_image),
    )


def test_reconstruct_duplicate_and_unordered_planes(gray_image):
    expected = slicing.reconstruct_from_planes(gray_image, [7, 5, 2])
    actual = slicing.reconstruct_from_planes(gray_image, [2, 7, 5, 7, 2])
    np.testing.assert_array_equal(actual, expected)


def test_reconstruct_accepts_generator_set_and_ndarray():
    image = np.array([[181]], dtype=np.uint8)
    expected = np.array([[160]], dtype=np.uint8)
    np.testing.assert_array_equal(
        slicing.reconstruct_from_planes(image, (p for p in (7, 5))), expected
    )
    np.testing.assert_array_equal(
        slicing.reconstruct_from_planes(image, {5, 7}), expected
    )
    np.testing.assert_array_equal(
        slicing.reconstruct_from_planes(image, np.array([7, 5], dtype=np.int32)),
        expected,
    )


@pytest.mark.parametrize("shape", ALL_SHAPES_GRAY + ALL_SHAPES_RGB)
def test_reconstruct_preserves_dimensions_dtype_and_input(shape):
    rng = np.random.default_rng(303)
    image = rng.integers(0, 256, size=shape, dtype=np.uint8)
    before = image.copy()
    out = slicing.reconstruct_from_planes(image, [7, 6, 5, 4])
    assert out.shape == shape
    assert out.dtype == np.uint8
    np.testing.assert_array_equal(image, before)


@pytest.mark.parametrize(
    "planes,exc_type",
    [
        ([-1], ValueError),
        ([8], ValueError),
        ([7, -1], ValueError),
        ([1.0], TypeError),
        ([True], TypeError),
        ([False], TypeError),
        (["1"], TypeError),
        ([None], TypeError),
    ],
)
def test_reconstruct_rejects_invalid_planes(planes, exc_type):
    image = np.zeros((2, 2), dtype=np.uint8)
    with pytest.raises(exc_type):
        slicing.reconstruct_from_planes(image, planes)


@pytest.mark.parametrize("bad_iterable", ["abc", "7", b"\x07", 5, None])
def test_reconstruct_rejects_string_bytes_and_non_iterables(bad_iterable):
    image = np.zeros((2, 2), dtype=np.uint8)
    with pytest.raises(TypeError):
        slicing.reconstruct_from_planes(image, bad_iterable)


# ---------------------------------------------------------------------------
# 4. Global thresholding: global_threshold
# ---------------------------------------------------------------------------


def test_global_threshold_is_strictly_greater():
    image = np.array([[0, 127, 128, 255]], dtype=np.uint8)
    expected = np.array([[0, 0, 255, 255]], dtype=np.uint8)
    np.testing.assert_array_equal(slicing.global_threshold(image, 127), expected)


def test_global_threshold_boundaries():
    image = np.array([[0, 1, 128, 255]], dtype=np.uint8)
    # T = 0: only 0 stays 0; 1..255 map to 255
    np.testing.assert_array_equal(
        slicing.global_threshold(image, 0),
        np.array([[0, 255, 255, 255]], dtype=np.uint8),
    )
    # T = 255: no uint8 luminance exceeds 255 -> all 0
    np.testing.assert_array_equal(
        slicing.global_threshold(image, 255),
        np.array([[0, 0, 0, 0]], dtype=np.uint8),
    )
    # NumPy integer threshold accepted
    np.testing.assert_array_equal(
        slicing.global_threshold(image, np.uint8(128)),
        np.array([[0, 0, 0, 255]], dtype=np.uint8),
    )


def test_global_threshold_rgb_uses_bt601_luminance():
    # Pure red (255, 0, 0) has Y = 76.245 -> > 76 (white) and <= 77 (black)
    red = np.array([[[255, 0, 0]]], dtype=np.uint8)
    np.testing.assert_array_equal(
        slicing.global_threshold(red, 76), np.array([[[255, 255, 255]]], dtype=np.uint8)
    )
    np.testing.assert_array_equal(
        slicing.global_threshold(red, 77), np.array([[[0, 0, 0]]], dtype=np.uint8)
    )


@pytest.mark.parametrize("shape", ALL_SHAPES_GRAY + ALL_SHAPES_RGB)
def test_global_threshold_dimensions_dtype_and_immutability(shape):
    rng = np.random.default_rng(404)
    image = rng.integers(0, 256, size=shape, dtype=np.uint8)
    before = image.copy()
    out = slicing.global_threshold(image, 120)
    assert out.shape == shape
    assert out.dtype == np.uint8
    assert set(np.unique(out)).issubset({0, 255})
    np.testing.assert_array_equal(image, before)


@pytest.mark.parametrize(
    "threshold,exc_type",
    [
        (-1, ValueError),
        (256, ValueError),
        (-100, ValueError),
        (1.0, TypeError),
        (127.5, TypeError),
        (True, TypeError),
        (False, TypeError),
        ("128", TypeError),
        (None, TypeError),
    ],
)
def test_global_threshold_rejects_invalid_threshold(threshold, exc_type):
    image = np.zeros((2, 2), dtype=np.uint8)
    with pytest.raises(exc_type):
        slicing.global_threshold(image, threshold)


# ---------------------------------------------------------------------------
# 5. Otsu automatic thresholding: otsu_threshold
# ---------------------------------------------------------------------------


def test_otsu_separates_bimodal_image():
    image = np.array([[10, 10, 200, 200], [10, 200, 200, 10]], dtype=np.uint8)
    expected = np.array([[0, 0, 255, 255], [0, 255, 255, 0]], dtype=np.uint8)
    np.testing.assert_array_equal(slicing.otsu_threshold(image), expected)


def test_otsu_boundary_extremes_and_adjacent_levels():
    extremes = np.array([[0, 255]], dtype=np.uint8)
    np.testing.assert_array_equal(
        slicing.otsu_threshold(extremes), np.array([[0, 255]], dtype=np.uint8)
    )
    adjacent = np.array([[127, 128]], dtype=np.uint8)
    np.testing.assert_array_equal(
        slicing.otsu_threshold(adjacent), np.array([[0, 255]], dtype=np.uint8)
    )


def test_otsu_matches_independent_brute_force_search():
    rng = np.random.default_rng(2026)
    for _ in range(10):
        image = rng.integers(0, 256, size=(8, 9), dtype=np.uint8)
        best_t = brute_force_otsu_threshold(image)
        expected = slicing.global_threshold(image, best_t)
        np.testing.assert_array_equal(slicing.otsu_threshold(image), expected)


def test_otsu_output_is_binary(gray_image):
    before = gray_image.copy()
    result = slicing.otsu_threshold(gray_image)
    assert result.shape == gray_image.shape
    assert result.dtype == np.uint8
    assert set(np.unique(result)).issubset({0, 255})
    np.testing.assert_array_equal(gray_image, before)


def test_otsu_rgb_bimodal_image():
    # Neutral dark (10,10,10) vs neutral bright (200,200,200)
    dark = [10, 10, 10]
    bright = [200, 200, 200]
    rgb = np.array([[dark, bright], [bright, dark]], dtype=np.uint8)
    expected = np.array(
        [[[0, 0, 0], [255, 255, 255]], [[255, 255, 255], [0, 0, 0]]], dtype=np.uint8
    )
    np.testing.assert_array_equal(slicing.otsu_threshold(rgb), expected)


def test_otsu_uniform_image_has_deterministic_output():
    # Single-class variance is 0 everywhere -> argmax selects T*=0:
    # uniform 0 -> all 0; uniform positive -> all 255 (documented limitation BUG-08).
    zeros = np.zeros((4, 4), dtype=np.uint8)
    mids = np.full((4, 4), 128, dtype=np.uint8)
    highs = np.full((4, 4), 255, dtype=np.uint8)
    np.testing.assert_array_equal(slicing.otsu_threshold(zeros), zeros)
    np.testing.assert_array_equal(slicing.otsu_threshold(mids), highs)
    np.testing.assert_array_equal(slicing.otsu_threshold(highs), highs)


@pytest.mark.parametrize("shape", ALL_SHAPES_GRAY + ALL_SHAPES_RGB)
def test_otsu_preserves_dimensions_and_dtype(shape):
    rng = np.random.default_rng(505)
    image = rng.integers(0, 256, size=shape, dtype=np.uint8)
    out = slicing.otsu_threshold(image)
    assert out.shape == shape
    assert out.dtype == np.uint8
    assert set(np.unique(out)).issubset({0, 255})


# ---------------------------------------------------------------------------
# 6. Adaptive (local-mean) thresholding: adaptive_threshold
# ---------------------------------------------------------------------------


def test_adaptive_constant_image_with_zero_offset_is_all_black():
    image = np.full((5, 5), 100, dtype=np.uint8)
    result = slicing.adaptive_threshold(image, block_size=3, c=0.0)
    np.testing.assert_array_equal(result, np.zeros_like(image))


def test_adaptive_constant_image_with_positive_and_negative_offsets():
    image = np.full((5, 5), 100, dtype=np.uint8)
    # T(x,y) = 100 - 1 = 99 -> 100 > 99 is True -> all 255
    np.testing.assert_array_equal(
        slicing.adaptive_threshold(image, block_size=3, c=1),
        np.full_like(image, 255),
    )
    # T(x,y) = 100 - (-1) = 101 -> 100 > 101 is False -> all 0
    np.testing.assert_array_equal(
        slicing.adaptive_threshold(image, block_size=3, c=-1.0),
        np.zeros_like(image),
    )


def test_adaptive_bright_centre_is_detected():
    # 3x3 image: eight 100s and centre 200 -> every 3x3 window (with edge pad)
    # has centre mean = 1000/9 = 111.111...; at corners/edges mean <= 111.111...
    # but pixel value is 100 <= mean, whereas centre 200 > 111.111 -> 255.
    image = np.full((3, 3), 100, dtype=np.uint8)
    image[1, 1] = 200
    expected = np.zeros((3, 3), dtype=np.uint8)
    expected[1, 1] = 255
    np.testing.assert_array_equal(
        slicing.adaptive_threshold(image, block_size=3, c=0.0), expected
    )


def test_adaptive_defaults_and_numpy_numeric_parameters(gray_image):
    default_res = slicing.adaptive_threshold(gray_image)
    explicit_res = slicing.adaptive_threshold(
        gray_image, block_size=np.int32(11), c=np.float32(2.0)
    )
    np.testing.assert_array_equal(default_res, explicit_res)


@pytest.mark.parametrize("block_size,c", [(3, 0.0), (5, 2.0), (7, -3.0), (11, 4.5)])
def test_adaptive_matches_naive_local_mean(block_size, c):
    rng = np.random.default_rng(700 + block_size)
    image = rng.integers(0, 256, size=(11, 9), dtype=np.uint8)
    expected = naive_adaptive_threshold(image, block_size=block_size, c=c)
    actual = slicing.adaptive_threshold(image, block_size=block_size, c=c)
    np.testing.assert_array_equal(actual, expected)


def test_adaptive_block_larger_than_image_matches_naive():
    rng = np.random.default_rng(999)
    image = rng.integers(0, 256, size=(4, 5), dtype=np.uint8)
    expected = naive_adaptive_threshold(image, block_size=9, c=1.5)
    actual = slicing.adaptive_threshold(image, block_size=9, c=1.5)
    np.testing.assert_array_equal(actual, expected)


def test_adaptive_rgb_uses_luminance():
    # Centre green pixel (Y=149.685) surrounded by blue pixels (Y=29.070)
    rgb = np.zeros((3, 3, 3), dtype=np.uint8)
    rgb[..., 2] = 255
    rgb[1, 1] = [0, 255, 0]
    result = slicing.adaptive_threshold(rgb, block_size=3, c=0.0)
    expected = np.zeros((3, 3, 3), dtype=np.uint8)
    expected[1, 1] = [255, 255, 255]
    np.testing.assert_array_equal(result, expected)


@pytest.mark.parametrize("shape", ALL_SHAPES_GRAY + ALL_SHAPES_RGB)
def test_adaptive_dimensions_dtype_and_immutability(shape):
    rng = np.random.default_rng(606)
    image = rng.integers(0, 256, size=shape, dtype=np.uint8)
    before = image.copy()
    out = slicing.adaptive_threshold(image, block_size=3, c=2.0)
    assert out.shape == shape
    assert out.dtype == np.uint8
    assert set(np.unique(out)).issubset({0, 255})
    np.testing.assert_array_equal(image, before)


@pytest.mark.parametrize(
    "block_size,exc_type",
    [
        (2, ValueError),
        (4, ValueError),
        (10, ValueError),
        (1, ValueError),
        (0, ValueError),
        (-3, ValueError),
        (3.0, TypeError),
        (True, TypeError),
        (False, TypeError),
        ("11", TypeError),
        (None, TypeError),
    ],
)
def test_adaptive_rejects_invalid_block_size(block_size, exc_type):
    image = np.zeros((5, 5), dtype=np.uint8)
    with pytest.raises(exc_type):
        slicing.adaptive_threshold(image, block_size=block_size, c=2.0)


@pytest.mark.parametrize(
    "c,exc_type",
    [
        (np.nan, ValueError),
        (np.inf, ValueError),
        (-np.inf, ValueError),
        (True, TypeError),
        (False, TypeError),
        ("2", TypeError),
        (None, TypeError),
        (1 + 2j, TypeError),
    ],
)
def test_adaptive_rejects_invalid_offset(c, exc_type):
    image = np.zeros((5, 5), dtype=np.uint8)
    with pytest.raises(exc_type):
        slicing.adaptive_threshold(image, block_size=3, c=c)


# ---------------------------------------------------------------------------
# 7. Shared image validation & BT.601 luminance consistency across all functions
# ---------------------------------------------------------------------------

ALL_SLICING_CALLS = [
    pytest.param(lambda img: slicing.intensity_slice(img, 50, 200), id="intensity_slice"),
    pytest.param(lambda img: slicing.extract_bit_plane(img, 3), id="extract_bit_plane"),
    pytest.param(lambda img: slicing.reconstruct_from_planes(img, [7, 6]), id="reconstruct_from_planes"),
    pytest.param(lambda img: slicing.global_threshold(img, 128), id="global_threshold"),
    pytest.param(lambda img: slicing.otsu_threshold(img), id="otsu_threshold"),
    pytest.param(lambda img: slicing.adaptive_threshold(img, block_size=3, c=2.0), id="adaptive_threshold"),
]


@pytest.mark.parametrize("call", ALL_SLICING_CALLS)
@pytest.mark.parametrize("bad_input", [[[0, 1], [2, 3]], ((0, 1), (2, 3)), None, 128])
def test_rejects_non_numpy_input(call, bad_input):
    with pytest.raises(TypeError):
        call(bad_input)


@pytest.mark.parametrize("call", ALL_SLICING_CALLS)
@pytest.mark.parametrize(
    "dtype", [np.float32, np.float64, np.int32, np.uint16, np.bool_]
)
def test_rejects_non_uint8_dtype(call, dtype):
    image = np.zeros((3, 3), dtype=dtype)
    with pytest.raises(ValueError):
        call(image)


@pytest.mark.parametrize("call", ALL_SLICING_CALLS)
@pytest.mark.parametrize(
    "shape", [(4,), (2, 2, 1), (2, 2, 2), (2, 2, 4), (1, 2, 2, 3)]
)
def test_rejects_invalid_shapes(call, shape):
    image = np.zeros(shape, dtype=np.uint8)
    with pytest.raises(ValueError):
        call(image)


def test_luminance_reference_matches_implementation_decisions():
    # Primaries: Blue Y=29.070, Red Y=76.245, Green Y=149.685
    rgb = np.array([[[0, 0, 255], [255, 0, 0], [0, 255, 0]]], dtype=np.uint8)
    ref_lum = bt601_luminance(rgb)
    for threshold in (28, 29, 30, 76, 77, 149, 150):
        expected_mask = ref_lum > threshold
        expected = np.broadcast_to(
            np.where(expected_mask[..., None], 255, 0).astype(np.uint8), rgb.shape
        )
        np.testing.assert_array_equal(
            slicing.global_threshold(rgb, threshold), expected
        )
