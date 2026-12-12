"""Integration tests across the modules that are actually implemented.

Available path: ``image_io`` <-> ``ImagePipeline`` <-> ``intensity``/``slicing``
and the CustomTkinter shell's ``apply_operation`` adapter.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from src.algorithms import histogram, intensity, noise, sharpening, slicing, smoothing
from src.core import image_io
from src.core.pipeline import ImagePipeline

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_pipeline_with_intensity_negative_and_undo(gray_image):
    pipeline = ImagePipeline()
    pipeline.load(gray_image)
    processed = pipeline.apply(intensity.negative, step_name="negative")

    np.testing.assert_array_equal(processed, intensity.negative(gray_image))
    np.testing.assert_array_equal(pipeline.undo(), gray_image)
    np.testing.assert_array_equal(pipeline.redo(), processed)


def test_pipeline_with_slicing_threshold_and_undo(gray_image):
    pipeline = ImagePipeline()
    pipeline.load(gray_image)
    processed = pipeline.apply(slicing.global_threshold, 127, step_name="threshold")

    np.testing.assert_array_equal(processed, slicing.global_threshold(gray_image, 127))
    np.testing.assert_array_equal(pipeline.undo(), gray_image)
    np.testing.assert_array_equal(pipeline.redo(), processed)


def test_pipeline_chains_three_implemented_operations(gray_image):
    pipeline = ImagePipeline()
    pipeline.load(gray_image)

    pipeline.apply(intensity.gamma_correction, 0.5, step_name="gamma")
    pipeline.apply(slicing.global_threshold, 127, step_name="threshold")
    pipeline.apply(intensity.negative, step_name="negative")

    assert pipeline.history == ["gamma", "threshold", "negative"]
    assert pipeline.current.shape == gray_image.shape
    assert pipeline.current.dtype == np.uint8

    # Undo the whole chain one step at a time.
    pipeline.undo()
    pipeline.undo()
    pipeline.undo()
    np.testing.assert_array_equal(pipeline.current, gray_image)
    assert pipeline.history == []


def test_pipeline_preserves_rgb_shape_through_intensity_and_slicing(rgb_image):
    pipeline = ImagePipeline()
    pipeline.load(rgb_image)

    for func, kwargs in (
        (intensity.negative, {}),
        (intensity.log_transform, {}),
        (intensity.gamma_correction, {"gamma": 0.8}),
        (intensity.contrast_stretching, {"r1": 40, "r2": 210, "s1": 10, "s2": 240}),
        (slicing.intensity_slice, {"lower": 60, "upper": 180}),
        (slicing.extract_bit_plane, {"plane": 7}),
        (slicing.reconstruct_from_planes, {"planes": [7, 6, 5]}),
        (slicing.global_threshold, {"threshold": 127}),
        (slicing.otsu_threshold, {}),
        (slicing.adaptive_threshold, {"block_size": 3, "c": 2}),
    ):
        result = pipeline.apply(func, **kwargs)
        assert result.shape == rgb_image.shape
        assert result.dtype == np.uint8

    assert len(pipeline.history) == 10


def test_pipeline_rejects_shape_changing_algorithm(gray_image):
    pipeline = ImagePipeline()
    pipeline.load(gray_image)

    def crop(image):
        return image[:-1, :-1]

    with pytest.raises(ValueError):
        pipeline.apply(crop)
    np.testing.assert_array_equal(pipeline.current, gray_image)
    assert pipeline.can_undo is False


def test_file_io_pipeline_save_reload_roundtrip(tmp_path, rgb_image):
    source = tmp_path / "source.png"
    destination = tmp_path / "result.png"
    image_io.save_image(str(source), rgb_image)

    loaded = image_io.load_image(str(source))
    pipeline = ImagePipeline()
    pipeline.load(loaded)
    processed = pipeline.apply(intensity.negative, step_name="negative")
    image_io.save_image(str(destination), processed)

    reloaded = image_io.load_image(str(destination))
    np.testing.assert_array_equal(reloaded, processed)
    np.testing.assert_array_equal(reloaded, intensity.negative(rgb_image))


def test_all_implemented_algorithms_do_not_mutate_inputs(gray_image, rgb_image):
    operations = (
        (intensity.negative, {}),
        (intensity.log_transform, {}),
        (intensity.gamma_correction, {"gamma": 1.3}),
        (intensity.contrast_stretching, {"r1": 30, "r2": 220, "s1": 5, "s2": 250}),
        (slicing.intensity_slice, {"lower": 30, "upper": 200}),
        (slicing.extract_bit_plane, {"plane": 3}),
        (slicing.reconstruct_from_planes, {"planes": [7, 6, 5, 4]}),
        (slicing.global_threshold, {"threshold": 100}),
        (slicing.otsu_threshold, {}),
        (slicing.adaptive_threshold, {"block_size": 3, "c": 1}),
        (histogram.compute_histogram, {}),
        (histogram.histogram_equalization, {}),
        (histogram.clahe, {"clip_limit": 2.0, "tile_grid_size": (2, 2)}),
        (smoothing.box_filter, {"kernel_size": 3}),
        (smoothing.gaussian_filter, {"kernel_size": 3}),
        (smoothing.median_filter, {"kernel_size": 3}),
        (smoothing.min_filter, {"kernel_size": 3}),
        (smoothing.max_filter, {"kernel_size": 3}),
        (sharpening.laplacian_sharpening, {}),
        (sharpening.unsharp_masking, {}),
        (sharpening.high_boost_filtering, {}),
        (sharpening.sobel_sharpening, {}),
        (sharpening.prewitt_sharpening, {}),
        (noise.add_salt_pepper_noise, {"amount": 0.1}),
        (noise.add_gaussian_noise, {"sigma": 5}),
        (noise.add_speckle_noise, {"sigma": 0.1}),
        (noise.bilateral_filter, {}),
    )
    for image in (gray_image, rgb_image):
        before = image.copy()
        for func, kwargs in operations:
            np.random.seed(2026)
            func(image, **kwargs)
        np.testing.assert_array_equal(image, before)


def test_pipeline_chains_all_implemented_modules(gray_image):
    pipeline = ImagePipeline()
    pipeline.load(gray_image)

    np.random.seed(2026)
    pipeline.apply(histogram.histogram_equalization, step_name="equalize")
    pipeline.apply(smoothing.box_filter, 3, step_name="box")
    pipeline.apply(sharpening.unsharp_masking, step_name="unsharp")
    pipeline.apply(sharpening.sobel_sharpening, step_name="sobel")
    pipeline.apply(noise.add_gaussian_noise, sigma=3, step_name="gaussian noise")
    pipeline.apply(noise.bilateral_filter, step_name="bilateral")

    assert pipeline.history == ["equalize", "box", "unsharp", "sobel", "gaussian noise", "bilateral"]
    assert pipeline.current.shape == gray_image.shape
    assert pipeline.current.dtype == np.uint8

    for _ in range(len(pipeline.history)):
        pipeline.undo()
    np.testing.assert_array_equal(pipeline.current, gray_image)
    assert pipeline.history == []


def test_pipeline_preserves_rgb_shape_through_new_modules(rgb_image):
    pipeline = ImagePipeline()
    pipeline.load(rgb_image)

    np.random.seed(2026)
    for func, kwargs in (
        (histogram.histogram_equalization, {}),
        (histogram.histogram_matching, {"reference": rgb_image}),
        (histogram.clahe, {"clip_limit": 2.0, "tile_grid_size": (2, 2)}),
        (smoothing.box_filter, {"kernel_size": 3}),
        (smoothing.gaussian_filter, {"kernel_size": 3}),
        (smoothing.median_filter, {"kernel_size": 3}),
        (smoothing.min_filter, {"kernel_size": 3}),
        (smoothing.max_filter, {"kernel_size": 3}),
        (sharpening.laplacian_sharpening, {}),
        (sharpening.unsharp_masking, {}),
        (sharpening.high_boost_filtering, {}),
        (sharpening.sobel_sharpening, {}),
        (sharpening.prewitt_sharpening, {}),
        (noise.add_salt_pepper_noise, {"amount": 0.1}),
        (noise.add_gaussian_noise, {"sigma": 3}),
        (noise.add_speckle_noise, {"sigma": 0.1}),
        (noise.bilateral_filter, {}),
    ):
        result = pipeline.apply(func, **kwargs)
        assert result.shape == rgb_image.shape
        assert result.dtype == np.uint8

    assert len(pipeline.history) == 17


def test_gui_adapter_chains_real_algorithms(gui_app, monkeypatch, tmp_path, gray_image):
    from src.gui import app as app_module

    source = tmp_path / "input.png"
    image_io.save_image(str(source), gray_image)
    monkeypatch.setattr(app_module.filedialog, "askopenfilename", lambda **kwargs: str(source))
    gui_app.open_image()

    gui_app.apply_operation(intensity.gamma_correction, 0.5, step_name="gamma")
    gui_app.apply_operation(slicing.otsu_threshold, step_name="otsu")
    gui_app.update()

    assert gui_app.pipeline.history == ["gamma", "otsu"]
    assert gui_app.pipeline.current.shape == gray_image.shape
    assert gui_app.pipeline.current.dtype == np.uint8
    assert gui_app.viewer._ctk_images[1] is not None

    gui_app.undo()
    gui_app.update()
    assert gui_app.pipeline.history == ["gamma"]


def test_application_mainloop_startup_and_clean_shutdown(gui_app):
    """Launch a real Tk mainloop in a subprocess, then close it cleanly.

    The ``gui_app`` fixture guarantees that a Tk display is available in this
    environment; the subprocess is independent and starts its own interpreter.
    """
    code = (
        "from src.gui.app import DIPStudioApp\n"
        "app = DIPStudioApp()\n"
        "app.withdraw()\n"
        "app.after(300, app.destroy)\n"
        "app.mainloop()\n"
        "print('STARTUP_OK')\n"
    )
    completed = subprocess.run(
        [sys.executable, "-c", code],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert completed.returncode == 0, completed.stderr
    assert "STARTUP_OK" in completed.stdout
