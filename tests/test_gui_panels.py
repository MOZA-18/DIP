"""Integration tests for the Member 3 GUI panels.

These tests drive the real ``ControlPanel`` and ``HistogramPanel`` that are
already mounted in ``DIPStudioApp``.  They verify that the controls route real
algorithm functions through the existing ``apply_operation`` adapter and that
the histogram panel reflects the real pipeline arrays.  No GUI code is mocked
or rewritten.
"""

from __future__ import annotations

import numpy as np

from src.algorithms import histogram, intensity, smoothing


def test_control_panel_has_all_documented_tabs(gui_app):
    for name in ("Point", "Histogram", "Smoothing", "Sharpening", "Noise"):
        assert gui_app.control_panel.tabs.tab(name) is not None


def test_control_panel_applies_intensity_through_pipeline(gui_app, gray_image):
    gui_app.pipeline.load(gray_image)
    gui_app.control_panel._apply("intensity", "negative")

    assert gui_app.pipeline.history == ["negative"]
    np.testing.assert_array_equal(gui_app.pipeline.current, intensity.negative(gray_image))


def test_control_panel_applies_smoothing_with_selected_kernel(gui_app, gray_image):
    gui_app.pipeline.load(gray_image)
    gui_app.control_panel.kernel_menu.set("5")
    kernel_size = int(gui_app.control_panel.kernel_menu.get())
    gui_app.control_panel._apply("smoothing", "box_filter", kernel_size)

    assert gui_app.pipeline.history == ["box_filter"]
    np.testing.assert_array_equal(
        gui_app.pipeline.current, smoothing.box_filter(gray_image, kernel_size)
    )


def test_control_panel_applies_histogram_equalization(gui_app, gray_image):
    gui_app.pipeline.load(gray_image)
    gui_app.control_panel._apply(
        "histogram", "histogram_equalization", step_name="histogram equalization"
    )

    assert gui_app.pipeline.history == ["histogram equalization"]
    np.testing.assert_array_equal(
        gui_app.pipeline.current, histogram.histogram_equalization(gray_image)
    )


def test_control_panel_invalid_operation_does_not_change_pipeline(gui_app, gray_image):
    gui_app.pipeline.load(gray_image)
    before = gui_app.pipeline.current.copy()
    gui_app.control_panel._apply("intensity", "operation_that_does_not_exist")
    np.testing.assert_array_equal(gui_app.pipeline.current, before)
    assert gui_app.pipeline.history == []


def test_histogram_panel_draws_original_and_processed(gui_app, gray_image):
    panel = gui_app.histogram_panel
    panel.set_images(gray_image, gray_image)

    assert len(panel.original_axes.lines) == 1
    assert len(panel.processed_axes.lines) == 1
    original_counts = panel.original_axes.lines[0].get_ydata()
    processed_counts = panel.processed_axes.lines[0].get_ydata()
    assert len(original_counts) == 256
    assert len(processed_counts) == 256
    assert int(np.sum(original_counts)) == gray_image.size
    assert int(np.sum(processed_counts)) == gray_image.size


def test_histogram_panel_clears_to_no_image(gui_app, gray_image):
    panel = gui_app.histogram_panel
    panel.set_images(gray_image, gray_image)
    panel.set_images(None, None)

    assert len(panel.original_axes.lines) == 0
    assert len(panel.processed_axes.lines) == 0
    assert any(text.get_text() == "No image" for text in panel.original_axes.texts)


def test_histogram_panel_luminance_matches_bt601_rounding(gui_app):
    rgb = np.array([[[255, 0, 0], [0, 255, 0], [0, 0, 255], [128, 128, 128]]], dtype=np.uint8)
    luminance = gui_app.histogram_panel._luminance(rgb)
    np.testing.assert_array_equal(luminance, np.array([[76, 150, 29, 128]], dtype=np.uint8))


def test_histogram_panel_updates_after_pipeline_operation(gui_app, gray_image):
    panel = gui_app.histogram_panel
    gui_app.pipeline.load(gray_image)
    gui_app._refresh_image()
    gui_app.apply_operation(intensity.negative, step_name="negative")

    assert len(panel.processed_axes.lines) == 1
    counts = panel.processed_axes.lines[0].get_ydata()
    assert int(np.sum(counts)) == gray_image.size
    assert int(np.argmax(counts)) == int(np.argmax(np.bincount(intensity.negative(gray_image).ravel(), minlength=256)))


def test_histogram_panel_update_images_alias(gui_app, gray_image):
    panel = gui_app.histogram_panel
    panel.update_images(gray_image, None)
    assert len(panel.original_axes.lines) == 1
    assert len(panel.processed_axes.lines) == 0
