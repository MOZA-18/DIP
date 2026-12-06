"""Unit tests for src/algorithms/slicing.py (Task 5)."""

import numpy as np
import pytest

from src.algorithms.slicing import (
    adaptive_threshold,
    extract_bit_plane,
    global_threshold,
    intensity_slice,
    otsu_threshold,
    reconstruct_from_planes,
)

# Values chosen to sit below, on, and above the band [100, 150].
GRAY = np.array(
    [
        [50, 100, 130],
        [150, 200, 0],
    ],
    dtype=np.uint8,
)

BAND = (100, 150)


def test_binary_mode_grayscale():
    result = intensity_slice(GRAY, *BAND, mode="binary")

    expected = np.array(
        [
            [0, 255, 255],
            [255, 0, 0],
        ],
        dtype=np.uint8,
    )
    np.testing.assert_array_equal(result, expected)


def test_preserve_mode_grayscale():
    result = intensity_slice(GRAY, *BAND, mode="preserve")

    expected = np.array(
        [
            [50, 255, 255],
            [255, 200, 0],
        ],
        dtype=np.uint8,
    )
    np.testing.assert_array_equal(result, expected)


def test_default_mode_is_binary():
    default_result = intensity_slice(GRAY, *BAND)
    binary_result = intensity_slice(GRAY, *BAND, mode="binary")

    np.testing.assert_array_equal(default_result, binary_result)


def test_bounds_are_inclusive():
    image = np.array([[99, 100, 150, 151]], dtype=np.uint8)

    result = intensity_slice(image, 100, 150)

    expected = np.array([[0, 255, 255, 0]], dtype=np.uint8)
    np.testing.assert_array_equal(result, expected)


@pytest.mark.parametrize("mode", ["binary", "preserve"])
@pytest.mark.parametrize("shape", [(4, 5), (4, 5, 3)])
def test_shape_and_dtype_are_preserved(mode, shape):
    rng = np.random.default_rng(seed=0)
    image = rng.integers(0, 256, size=shape, dtype=np.uint8)

    result = intensity_slice(image, 100, 150, mode=mode)

    assert result.shape == image.shape
    assert result.dtype == np.uint8


def test_rgb_uses_luminance_not_per_channel():
    # Pure red (255, 0, 0) has BT.601 luminance 76.245, inside [70, 80].
    image = np.array([[[255, 0, 0]]], dtype=np.uint8)

    result = intensity_slice(image, 70, 80, mode="binary")

    expected = np.array([[[255, 255, 255]]], dtype=np.uint8)
    np.testing.assert_array_equal(result, expected)


def test_rgb_never_produces_colour_speckles():
    # Luminance is 100.55 (inside [90, 110]); pixel must be pure white, not channel-mixed.
    image = np.array([[[200, 50, 100]]], dtype=np.uint8)

    result = intensity_slice(image, 90, 110, mode="binary")

    assert tuple(result[0, 0]) == (255, 255, 255)


def test_rgb_preserve_mode_keeps_outside_colours():
    image = np.array([[[128, 128, 128], [10, 20, 30]]], dtype=np.uint8)

    result = intensity_slice(image, 100, 150, mode="preserve")

    expected = np.array([[[255, 255, 255], [10, 20, 30]]], dtype=np.uint8)
    np.testing.assert_array_equal(result, expected)


@pytest.mark.parametrize("mode", ["binary", "preserve"])
def test_input_is_not_mutated(mode):
    image = GRAY.copy()
    original = image.copy()

    intensity_slice(image, *BAND, mode=mode)

    np.testing.assert_array_equal(image, original)


def test_rejects_non_array():
    with pytest.raises(TypeError):
        intensity_slice([[0, 1], [2, 3]], 0, 255)


def test_rejects_wrong_dtype():
    with pytest.raises(ValueError):
        intensity_slice(np.zeros((2, 2), dtype=np.float32), 0, 255)


@pytest.mark.parametrize("shape", [(2,), (2, 2, 2), (2, 2, 4)])
def test_rejects_wrong_shape(shape):
    with pytest.raises(ValueError):
        intensity_slice(np.zeros(shape, dtype=np.uint8), 0, 255)


@pytest.mark.parametrize("shape", [(0, 0), (0, 5), (0, 5, 3)])
def test_rejects_empty_image(shape):
    empty = np.zeros(shape, dtype=np.uint8)
    for fn, args in (
        (intensity_slice, (0, 255)),
        (extract_bit_plane, (7,)),
        (reconstruct_from_planes, ([7],)),
        (global_threshold, (128,)),
        (otsu_threshold, ()),
        (adaptive_threshold, ()),
    ):
        with pytest.raises(ValueError):
            fn(empty, *args)


@pytest.mark.parametrize(
    "lower, upper",
    [
        (-1, 10),
        (10, 256),
        (200, 100),
    ],
)
def test_rejects_invalid_bounds(lower, upper):
    with pytest.raises(ValueError):
        intensity_slice(GRAY, lower, upper)


def test_accepts_float_slider_bounds():
    np.testing.assert_array_equal(
        intensity_slice(GRAY, 100.0, 150.0),
        intensity_slice(GRAY, 100, 150),
    )
    with pytest.raises(TypeError):
        intensity_slice(GRAY, "100", 150)


def test_rejects_invalid_mode():
    with pytest.raises(ValueError):
        intensity_slice(GRAY, *BAND, mode="rainbow")


# 0 = 00000000, 1 = 00000001, 128 = 10000000, 156 = 10011100, 255 = 11111111
PLANE_IMAGE = np.array([[0, 1, 128, 156, 255]], dtype=np.uint8)


def test_extract_plane_7_selects_the_most_significant_bit():
    result = extract_bit_plane(PLANE_IMAGE, 7)

    expected = np.array([[0, 0, 255, 255, 255]], dtype=np.uint8)
    np.testing.assert_array_equal(result, expected)


def test_extract_plane_0_selects_the_least_significant_bit():
    result = extract_bit_plane(PLANE_IMAGE, 0)

    expected = np.array([[0, 255, 0, 0, 255]], dtype=np.uint8)
    np.testing.assert_array_equal(result, expected)


@pytest.mark.parametrize("plane", range(8))
@pytest.mark.parametrize("shape", [(4, 5), (4, 5, 3)])
def test_extract_shape_dtype_and_binary_values(plane, shape):
    rng = np.random.default_rng(seed=1)
    image = rng.integers(0, 256, size=shape, dtype=np.uint8)

    result = extract_bit_plane(image, plane)

    assert result.shape == image.shape
    assert result.dtype == np.uint8
    assert set(np.unique(result)).issubset({0, 255})


def test_extract_rgb_works_per_channel():
    # R=1 has bit 0 set, G=2 has bit 1 set, B=4 has bit 2 set.
    image = np.array([[[1, 2, 4]]], dtype=np.uint8)

    np.testing.assert_array_equal(
        extract_bit_plane(image, 0),
        np.array([[[255, 0, 0]]], dtype=np.uint8),
    )
    np.testing.assert_array_equal(
        extract_bit_plane(image, 1),
        np.array([[[0, 255, 0]]], dtype=np.uint8),
    )
    np.testing.assert_array_equal(
        extract_bit_plane(image, 2),
        np.array([[[0, 0, 255]]], dtype=np.uint8),
    )


def test_extract_does_not_mutate_input():
    image = PLANE_IMAGE.copy()
    original = image.copy()

    extract_bit_plane(image, 3)

    np.testing.assert_array_equal(image, original)


def test_reconstruct_from_all_planes_is_identity():
    rng = np.random.default_rng(seed=2)
    image = rng.integers(0, 256, size=(6, 7, 3), dtype=np.uint8)

    result = reconstruct_from_planes(image, range(8))

    np.testing.assert_array_equal(result, image)


def test_reconstruct_from_selected_planes_known_value():
    # 156 = 10011100
    image = np.array([[156]], dtype=np.uint8)

    # bits 7, 6, 5 -> 128
    np.testing.assert_array_equal(
        reconstruct_from_planes(image, [7, 6, 5]),
        np.array([[128]], dtype=np.uint8),
    )
    # bits 4, 3, 2 -> 16 + 8 + 4 = 28
    np.testing.assert_array_equal(
        reconstruct_from_planes(image, [4, 3, 2]),
        np.array([[28]], dtype=np.uint8),
    )


def test_reconstruct_empty_plane_list_is_black():
    image = np.array([[123, 45]], dtype=np.uint8)

    result = reconstruct_from_planes(image, [])

    np.testing.assert_array_equal(result, np.zeros_like(image))


def test_reconstruct_ignores_duplicates_and_order():
    image = np.array([[156]], dtype=np.uint8)

    first = reconstruct_from_planes(image, [7, 6, 5])
    second = reconstruct_from_planes(image, [5, 7, 6, 7])

    np.testing.assert_array_equal(first, second)


@pytest.mark.parametrize("shape", [(4, 5), (4, 5, 3)])
def test_reconstruct_shape_and_dtype(shape):
    rng = np.random.default_rng(seed=3)
    image = rng.integers(0, 256, size=shape, dtype=np.uint8)

    result = reconstruct_from_planes(image, [7, 5, 0])

    assert result.shape == image.shape
    assert result.dtype == np.uint8


def test_reconstruct_rgb_per_channel():
    image = np.array([[[1, 2, 4]]], dtype=np.uint8)

    result = reconstruct_from_planes(image, [0, 1, 2])

    np.testing.assert_array_equal(result, image)


def test_reconstruct_does_not_mutate_input():
    image = np.array([[156, 12]], dtype=np.uint8)
    original = image.copy()

    reconstruct_from_planes(image, [7, 6])

    np.testing.assert_array_equal(image, original)


@pytest.mark.parametrize("plane", [-1, 8, 1.5, "7"])
def test_extract_rejects_invalid_plane(plane):
    with pytest.raises((TypeError, ValueError)):
        extract_bit_plane(PLANE_IMAGE, plane)


def test_reconstruct_rejects_bare_integer():
    with pytest.raises(TypeError):
        reconstruct_from_planes(PLANE_IMAGE, 7)


def test_reconstruct_rejects_non_iterable():
    with pytest.raises(TypeError):
        reconstruct_from_planes(PLANE_IMAGE, None)


@pytest.mark.parametrize("planes", [[8], [-1], [1.5], ["7"]])
def test_reconstruct_rejects_invalid_planes(planes):
    with pytest.raises((TypeError, ValueError)):
        reconstruct_from_planes(PLANE_IMAGE, planes)


THRESH_IMAGE = np.array(
    [
        [0, 50, 100],
        [150, 200, 255],
    ],
    dtype=np.uint8,
)


def test_global_threshold_basic():
    result = global_threshold(THRESH_IMAGE, 100)

    expected = np.array(
        [
            [0, 0, 0],
            [255, 255, 255],
        ],
        dtype=np.uint8,
    )
    np.testing.assert_array_equal(result, expected)


def test_global_threshold_boundary_is_exclusive():
    image = np.array([[99, 100, 101]], dtype=np.uint8)

    result = global_threshold(image, 100)

    np.testing.assert_array_equal(result, np.array([[0, 0, 255]], dtype=np.uint8))


def test_global_threshold_extremes():
    image = np.array([[0, 128, 255]], dtype=np.uint8)

    np.testing.assert_array_equal(
        global_threshold(image, 0),
        np.array([[0, 255, 255]], dtype=np.uint8),
    )
    np.testing.assert_array_equal(
        global_threshold(image, 255),
        np.array([[0, 0, 0]], dtype=np.uint8),
    )


def test_global_threshold_rgb_returns_binary_rgb():
    image = np.array([[[10, 20, 30], [200, 210, 220]]], dtype=np.uint8)

    result = global_threshold(image, 100)

    assert result.shape == image.shape
    assert result.dtype == np.uint8
    for pixel in result.reshape(-1, 3):
        assert tuple(pixel) in ((0, 0, 0), (255, 255, 255))


def test_global_threshold_does_not_mutate_input():
    image = THRESH_IMAGE.copy()
    original = image.copy()

    global_threshold(image, 100)

    np.testing.assert_array_equal(image, original)


def test_otsu_threshold_returns_binary():
    rng = np.random.default_rng(5)
    image = rng.integers(0, 256, size=(32, 40), dtype=np.uint8)
    image[:16, :] = rng.integers(0, 80, size=(16, 40), dtype=np.uint8)
    image[16:, :] = rng.integers(180, 256, size=(16, 40), dtype=np.uint8)

    result = otsu_threshold(image)

    assert result.shape == image.shape
    assert result.dtype == np.uint8
    assert set(np.unique(result)).issubset({0, 255})


def test_otsu_threshold_shape_and_dtype_rgb():
    rng = np.random.default_rng(6)
    image = rng.integers(0, 256, size=(8, 10, 3), dtype=np.uint8)

    result = otsu_threshold(image)

    assert result.shape == image.shape
    assert result.dtype == np.uint8


def test_otsu_threshold_uniform_image():
    image = np.full((8, 8), 128, dtype=np.uint8)

    result = otsu_threshold(image)

    assert result.shape == image.shape
    assert result.dtype == np.uint8


def test_otsu_threshold_does_not_mutate_input():
    image = THRESH_IMAGE.copy()
    original = image.copy()

    otsu_threshold(image)

    np.testing.assert_array_equal(image, original)


def test_otsu_threshold_separates_bimodal_image():
    rng = np.random.default_rng(11)
    image = np.vstack(
        [
            rng.integers(0, 61, size=(16, 20), dtype=np.uint8),
            rng.integers(200, 256, size=(16, 20), dtype=np.uint8),
        ]
    )

    result = otsu_threshold(image)

    assert np.all(result[:16, :] == 0)
    assert np.all(result[16:, :] == 255)


def test_otsu_threshold_separates_close_rgb_luminance():
    # Pure red has BT.601 luminance 76.245 (rounds to 76); [77, 77, 77] has luminance 77.
    image = np.zeros((10, 10, 3), dtype=np.uint8)
    image[:5] = [255, 0, 0]
    image[5:] = [77, 77, 77]

    result = otsu_threshold(image)

    assert np.all(result[:5] == 0)
    assert np.all(result[5:] == 255)


def test_adaptive_threshold_returns_binary():
    rng = np.random.default_rng(7)
    image = rng.integers(0, 256, size=(32, 40), dtype=np.uint8)

    result = adaptive_threshold(image, block_size=11, c=2)

    assert result.shape == image.shape
    assert result.dtype == np.uint8
    assert set(np.unique(result)).issubset({0, 255})


def test_adaptive_threshold_shape_and_dtype_rgb():
    rng = np.random.default_rng(8)
    image = rng.integers(0, 256, size=(8, 10, 3), dtype=np.uint8)

    result = adaptive_threshold(image, block_size=5, c=3)

    assert result.shape == image.shape
    assert result.dtype == np.uint8


def test_adaptive_threshold_does_not_mutate_input():
    image = THRESH_IMAGE.copy()
    original = image.copy()

    adaptive_threshold(image, block_size=5, c=2)

    np.testing.assert_array_equal(image, original)


def test_adaptive_threshold_handles_uneven_lighting():
    image = np.zeros((20, 40), dtype=np.uint8)
    image[:, :20] = 60
    image[:, 20:] = 200
    image[10, 10] = 15
    image[10, 30] = 140

    result = adaptive_threshold(image, block_size=9, c=5)

    assert result[10, 10] == 0
    assert result[10, 30] == 0
    assert result[2, 2] == 255
    assert result[2, 35] == 255


def test_global_threshold_rejects_invalid_threshold():
    with pytest.raises(ValueError):
        global_threshold(THRESH_IMAGE, 256)
    with pytest.raises(ValueError):
        global_threshold(THRESH_IMAGE, -1)
    with pytest.raises(TypeError):
        global_threshold(THRESH_IMAGE, "100")
    np.testing.assert_array_equal(
        global_threshold(THRESH_IMAGE, 100.0),
        global_threshold(THRESH_IMAGE, 100),
    )


def test_adaptive_threshold_rejects_invalid_block_size():
    with pytest.raises(ValueError):
        adaptive_threshold(THRESH_IMAGE, block_size=10)
    with pytest.raises(ValueError):
        adaptive_threshold(THRESH_IMAGE, block_size=2)
    with pytest.raises(TypeError):
        adaptive_threshold(THRESH_IMAGE, block_size=11.0)


def test_adaptive_threshold_rejects_invalid_c():
    with pytest.raises((TypeError, ValueError)):
        adaptive_threshold(THRESH_IMAGE, c="x")
    with pytest.raises(ValueError):
        adaptive_threshold(THRESH_IMAGE, c=float("nan"))


@pytest.mark.parametrize("shape", [(8, 10), (8, 10, 3)])
def test_public_functions_work_with_default_arguments(shape):
    rng = np.random.default_rng(12)
    image = rng.integers(0, 256, size=shape, dtype=np.uint8)
    for fn in (
        intensity_slice,
        extract_bit_plane,
        reconstruct_from_planes,
        global_threshold,
        otsu_threshold,
        adaptive_threshold,
    ):
        result = fn(image)
        assert result.shape == image.shape
        assert result.dtype == np.uint8
