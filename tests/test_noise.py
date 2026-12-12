"""Unit and statistical tests for ``src/algorithms/noise.py`` (Module 9).

The noise generators use NumPy's global random state.  Tests therefore reseed
``np.random`` and reproduce the exact sequence of random calls made by each
implementation.  This verifies determinism without asserting fixed arrays that
would depend on an uncontrollable generator.  The bilateral filter is tested
through controlled synthetic images (constant, step edge, noisy constant).
"""

from __future__ import annotations

import numpy as np
import pytest

from src.algorithms import noise


# ---------------------------------------------------------------------------
# Salt-and-pepper noise
# ---------------------------------------------------------------------------


def test_salt_pepper_known_sequence_is_reproducible(gray_image):
    amount = 0.4
    np.random.seed(1234)
    result = noise.add_salt_pepper_noise(gray_image, amount=amount)

    np.random.seed(1234)
    rand = np.random.rand(gray_image.shape[0], gray_image.shape[1])
    expected = gray_image.copy()
    expected[rand < amount / 2] = 255
    expected[(rand >= amount / 2) & (rand < amount)] = 0
    np.testing.assert_array_equal(result, expected)


def test_salt_pepper_is_deterministic_for_a_fixed_seed(rgb_image):
    np.random.seed(99)
    first = noise.add_salt_pepper_noise(rgb_image, amount=0.3)
    np.random.seed(99)
    second = noise.add_salt_pepper_noise(rgb_image, amount=0.3)
    np.testing.assert_array_equal(first, second)


def test_salt_pepper_preserves_shape_dtype_and_input(gray_image, rgb_image):
    for image in (gray_image, rgb_image):
        before = image.copy()
        np.random.seed(7)
        result = noise.add_salt_pepper_noise(image, amount=0.2)
        assert result.shape == image.shape
        assert result.dtype == np.uint8
        np.testing.assert_array_equal(image, before)


def test_salt_pepper_amount_zero_is_identity(gray_image):
    np.random.seed(3)
    result = noise.add_salt_pepper_noise(gray_image, amount=0.0)
    np.testing.assert_array_equal(result, gray_image)


def test_salt_pepper_amount_one_replaces_every_pixel():
    image = np.full((20, 20), 128, dtype=np.uint8)
    np.random.seed(5)
    result = noise.add_salt_pepper_noise(image, amount=1.0)
    assert set(np.unique(result).tolist()) <= {0, 255}
    assert not np.any(result == 128)


def test_salt_pepper_fraction_is_close_to_amount_for_a_large_image():
    image = np.full((200, 200), 128, dtype=np.uint8)
    np.random.seed(2026)
    result = noise.add_salt_pepper_noise(image, amount=0.2)
    salt = np.count_nonzero(result == 255) / result.size
    pepper = np.count_nonzero(result == 0) / result.size
    assert salt == pytest.approx(0.1, abs=0.02)
    assert pepper == pytest.approx(0.1, abs=0.02)
    assert salt + pepper == pytest.approx(0.2, abs=0.02)


def test_salt_pepper_rgb_changes_whole_pixels_not_individual_channels():
    image = np.full((30, 30, 3), 100, dtype=np.uint8)
    np.random.seed(11)
    result = noise.add_salt_pepper_noise(image, amount=0.5)
    changed = np.any(result != image, axis=2)
    unchanged = np.all(result == image, axis=2)
    # A changed pixel is either entirely salt or entirely pepper.
    changed_values = result[changed]
    assert np.all((changed_values == 255) | (changed_values == 0))
    assert not np.any(changed & unchanged)


# ---------------------------------------------------------------------------
# Gaussian noise
# ---------------------------------------------------------------------------


def test_gaussian_noise_known_sequence_is_reproducible(gray_image):
    mean, sigma = 10.0, 15.0
    np.random.seed(4321)
    result = noise.add_gaussian_noise(gray_image, mean=mean, sigma=sigma)

    np.random.seed(4321)
    random_values = np.random.normal(mean, sigma, gray_image.shape)
    expected = np.clip(gray_image.astype(np.float32) + random_values, 0, 255).astype(np.uint8)
    np.testing.assert_array_equal(result, expected)


def test_gaussian_noise_parameters_shift_the_output():
    image = np.full((50, 50), 100, dtype=np.uint8)
    np.random.seed(1)
    shifted = noise.add_gaussian_noise(image, mean=25, sigma=0)
    np.testing.assert_array_equal(shifted, np.full((50, 50), 125, dtype=np.uint8))

    np.random.seed(1)
    negative = noise.add_gaussian_noise(image, mean=-200, sigma=0)
    np.testing.assert_array_equal(negative, np.zeros((50, 50), dtype=np.uint8))


def test_gaussian_noise_clips_to_uint8_range():
    np.random.seed(2)
    high = noise.add_gaussian_noise(np.full((100, 100), 250, dtype=np.uint8), mean=50, sigma=1)
    np.random.seed(2)
    low = noise.add_gaussian_noise(np.zeros((100, 100), dtype=np.uint8), mean=-50, sigma=1)
    assert high.min() >= 0 and high.max() <= 255
    assert low.min() >= 0 and low.max() <= 255
    assert high.mean() > 240
    assert low.mean() < 10


def test_gaussian_noise_statistics_match_requested_sigma():
    image = np.full((200, 200), 128, dtype=np.uint8)
    np.random.seed(123)
    result = noise.add_gaussian_noise(image, mean=0, sigma=5)
    assert result.dtype == np.uint8
    assert result.shape == image.shape
    assert abs(float(result.mean()) - 128.0) < 1.0
    assert result.std() == pytest.approx(5.0, abs=0.8)


def test_gaussian_noise_preserves_shape_dtype_and_input(gray_image, rgb_image):
    for image in (gray_image, rgb_image):
        before = image.copy()
        np.random.seed(8)
        result = noise.add_gaussian_noise(image)
        assert result.shape == image.shape
        assert result.dtype == np.uint8
        np.testing.assert_array_equal(image, before)


# ---------------------------------------------------------------------------
# Speckle noise
# ---------------------------------------------------------------------------


def test_speckle_noise_known_sequence_is_reproducible(gray_image):
    sigma = 0.2
    np.random.seed(2468)
    result = noise.add_speckle_noise(gray_image, sigma=sigma)

    np.random.seed(2468)
    random_values = np.random.normal(0, sigma, gray_image.shape)
    expected = np.clip(
        gray_image.astype(np.float32) + gray_image.astype(np.float32) * random_values,
        0,
        255,
    ).astype(np.uint8)
    np.testing.assert_array_equal(result, expected)


def test_speckle_noise_zero_image_remains_zero():
    image = np.zeros((50, 50), dtype=np.uint8)
    np.random.seed(1)
    np.testing.assert_array_equal(noise.add_speckle_noise(image, sigma=0.5), image)


def test_speckle_noise_sigma_zero_is_identity(gray_image):
    np.random.seed(2)
    np.testing.assert_array_equal(noise.add_speckle_noise(gray_image, sigma=0.0), gray_image)


def test_speckle_noise_scales_with_pixel_intensity():
    image = np.zeros((100, 200), dtype=np.uint8)
    image[:, :100] = 20
    image[:, 100:] = 200
    np.random.seed(7)
    result = noise.add_speckle_noise(image, sigma=0.1)
    dark_std = float(result[:, :100].std())
    bright_std = float(result[:, 100:].std())
    assert bright_std > 5 * dark_std
    assert abs(float(result[:, :100].mean()) - 20) < 2
    assert abs(float(result[:, 100:].mean()) - 200) < 5


def test_speckle_noise_preserves_shape_dtype_and_input(gray_image, rgb_image):
    for image in (gray_image, rgb_image):
        before = image.copy()
        np.random.seed(9)
        result = noise.add_speckle_noise(image)
        assert result.shape == image.shape
        assert result.dtype == np.uint8
        np.testing.assert_array_equal(image, before)


# ---------------------------------------------------------------------------
# Bilateral filter
# ---------------------------------------------------------------------------


def test_bilateral_filter_constant_image_is_unchanged():
    image = np.full((20, 20), 77, dtype=np.uint8)
    result = noise.bilateral_filter(image)
    np.testing.assert_array_equal(result, image)


def test_bilateral_filter_preserves_shape_dtype_and_input(gray_image, rgb_image):
    for image in (gray_image, rgb_image):
        before = image.copy()
        result = noise.bilateral_filter(image)
        assert result.shape == image.shape
        assert result.dtype == np.uint8
        np.testing.assert_array_equal(image, before)


def test_bilateral_filter_preserves_a_step_edge():
    image = np.zeros((41, 41), dtype=np.uint8)
    image[:, 20:] = 255
    result = noise.bilateral_filter(image, d=5, sigma_color=10, sigma_space=10)
    # With a small colour sigma the two regions must not be blended together.
    assert np.all(result[:, :18] == 0)
    assert np.all(result[:, 23:] == 255)


def test_bilateral_filter_reduces_gaussian_noise():
    original = np.full((64, 64), 128, dtype=np.uint8)
    np.random.seed(3)
    noisy = noise.add_gaussian_noise(original, mean=0, sigma=20)
    filtered = noise.bilateral_filter(noisy, d=7, sigma_color=50, sigma_space=7)
    before = float(np.abs(noisy.astype(int) - 128).mean())
    after = float(np.abs(filtered.astype(int) - 128).mean())
    assert after < before
    assert filtered.std() < noisy.std()


def test_bilateral_filter_small_image():
    image = np.array([[7]], dtype=np.uint8)
    result = noise.bilateral_filter(image)
    assert result.shape == (1, 1)
    assert result.dtype == np.uint8
