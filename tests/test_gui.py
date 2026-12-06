"""GUI and system-level tests for the implemented CustomTkinter shell.

These tests drive the real ``DIPStudioApp`` and real dialogs are monkeypatched
only at the Tk boundary (file selection).  No image-processing behaviour is
mocked.
"""

from __future__ import annotations

import numpy as np
import pytest

from src.algorithms import intensity, slicing
from src.core import image_io
from src.gui import app as app_module


def _load_into_app(gui_app, monkeypatch, image, path):
    image_io.save_image(str(path), image)
    monkeypatch.setattr(app_module.filedialog, "askopenfilename", lambda **kwargs: str(path))
    gui_app.open_image()
    gui_app.update()
    return path


def test_app_startup(gui_app):
    assert gui_app.title() == "Spatial Domain Image Enhancement Studio"
    assert gui_app.pipeline.has_image is False
    assert gui_app.status_var.get() == "Open an image to get started"
    assert gui_app._action_buttons["Save"].cget("state") == "disabled"
    assert gui_app._action_buttons["Reset"].cget("state") == "disabled"
    assert gui_app._action_buttons["Undo"].cget("state") == "disabled"
    assert gui_app._action_buttons["Redo"].cget("state") == "disabled"


def test_open_image_loads_real_file(gui_app, monkeypatch, tmp_path, rgb_image):
    _load_into_app(gui_app, monkeypatch, rgb_image, tmp_path / "input.png")

    assert gui_app.pipeline.has_image is True
    np.testing.assert_array_equal(gui_app.pipeline.current, rgb_image)
    assert gui_app._action_buttons["Save"].cget("state") == "normal"
    assert gui_app._action_buttons["Reset"].cget("state") == "normal"
    assert gui_app.viewer._ctk_images[0] is not None
    assert gui_app.viewer._ctk_images[1] is not None


def test_open_invalid_image_reports_error(gui_app, monkeypatch, tmp_path):
    errors = []
    monkeypatch.setattr(app_module.filedialog, "askopenfilename", lambda **kwargs: str(tmp_path / "missing.png"))
    monkeypatch.setattr(app_module.messagebox, "showerror", lambda *args, **kwargs: errors.append(args))

    gui_app.open_image()

    assert errors, "expected an error dialog for a missing file"
    assert gui_app.pipeline.has_image is False
    assert gui_app.status_var.get() == "Open an image to get started"


def test_cancelled_open_does_nothing(gui_app, monkeypatch):
    monkeypatch.setattr(app_module.filedialog, "askopenfilename", lambda **kwargs: "")
    gui_app.open_image()
    assert gui_app.pipeline.has_image is False


def test_save_image_writes_processed_array(gui_app, monkeypatch, tmp_path, rgb_image):
    _load_into_app(gui_app, monkeypatch, rgb_image, tmp_path / "input.png")
    gui_app.apply_operation(intensity.negative, step_name="negative")
    gui_app.update()

    out = tmp_path / "processed.png"
    monkeypatch.setattr(app_module.filedialog, "asksaveasfilename", lambda **kwargs: str(out))
    gui_app.save_image()

    assert out.exists()
    saved = image_io.load_image(str(out))
    np.testing.assert_array_equal(saved, gui_app.pipeline.current)
    assert "Saved" in gui_app.status_var.get()


def test_save_without_image_does_not_open_dialog(gui_app, monkeypatch):
    def fail(**kwargs):
        raise AssertionError("save dialog must not open without an image")

    monkeypatch.setattr(app_module.filedialog, "asksaveasfilename", fail)
    gui_app.save_image()  # must return silently


def test_apply_operation_undo_redo(gui_app, monkeypatch, tmp_path, rgb_image):
    _load_into_app(gui_app, monkeypatch, rgb_image, tmp_path / "input.png")
    original = gui_app.pipeline.current.copy()

    gui_app.apply_operation(intensity.negative, step_name="negative")
    gui_app.update()
    processed = gui_app.pipeline.current.copy()
    np.testing.assert_array_equal(processed, intensity.negative(original))
    assert gui_app.pipeline.history == ["negative"]
    assert "negative" in gui_app.status_var.get()
    assert gui_app._action_buttons["Undo"].cget("state") == "normal"

    gui_app.undo()
    gui_app.update()
    np.testing.assert_array_equal(gui_app.pipeline.current, original)
    assert gui_app.pipeline.history == []
    assert gui_app._action_buttons["Redo"].cget("state") == "normal"

    gui_app.redo()
    gui_app.update()
    np.testing.assert_array_equal(gui_app.pipeline.current, processed)
    assert gui_app.pipeline.history == ["negative"]


def test_apply_slicing_operation_through_pipeline(gui_app, monkeypatch, tmp_path, gray_image):
    _load_into_app(gui_app, monkeypatch, gray_image, tmp_path / "input.png")
    gui_app.apply_operation(slicing.global_threshold, 127, step_name="threshold")
    gui_app.update()
    np.testing.assert_array_equal(
        gui_app.pipeline.current, slicing.global_threshold(gray_image, 127)
    )
    assert gui_app.pipeline.history == ["threshold"]


def test_reset_restores_original(gui_app, monkeypatch, tmp_path, gray_image):
    _load_into_app(gui_app, monkeypatch, gray_image, tmp_path / "input.png")
    gui_app.apply_operation(intensity.negative, step_name="negative")
    gui_app.reset_image()
    gui_app.update()
    np.testing.assert_array_equal(gui_app.pipeline.current, gray_image)
    assert gui_app.pipeline.history == []


def test_theme_toggle(gui_app):
    assert gui_app._theme_is_dark is True
    assert gui_app.theme_button.cget("text") == "Light theme"
    gui_app.toggle_theme()
    assert gui_app._theme_is_dark is False
    assert gui_app.theme_button.cget("text") == "Dark theme"
    gui_app.toggle_theme()
    assert gui_app._theme_is_dark is True


def test_viewer_zoom_limits_and_fit(gui_app):
    viewer = gui_app.viewer
    for _ in range(20):
        viewer.zoom_in()
    assert viewer.zoom == pytest.approx(viewer.MAX_ZOOM)
    assert viewer.zoom_label.cget("text") == "400%"

    for _ in range(20):
        viewer.zoom_out()
    assert viewer.zoom == pytest.approx(viewer.MIN_ZOOM)
    assert viewer.zoom_label.cget("text") == "20%"

    viewer.fit_to_screen()
    assert viewer.zoom == pytest.approx(1.0)
    assert viewer._fit_to_screen is True
    assert viewer.zoom_label.cget("text") == "Fit to screen"


def test_viewer_renders_and_clears_images(gui_app, gray_image):
    viewer = gui_app.viewer
    viewer.set_images(gray_image, gray_image)
    gui_app.update()
    assert viewer._ctk_images[0] is not None
    assert viewer._ctk_images[1] is not None
    assert viewer._ctk_images[0]._size[0] <= gray_image.shape[1]

    viewer.clear()
    gui_app.update()
    assert viewer._ctk_images[0] is None
    assert viewer.original_image_label.cget("text") == "Open an image to preview"


def test_viewer_can_render_clear_and_render_again(gui_app):
    """Regression test: clearing must release the Tk image safely."""
    viewer = gui_app.viewer
    image = np.zeros((10, 10, 3), dtype=np.uint8)
    for _ in range(3):
        viewer.set_images(image, image)
        gui_app.update()
        assert viewer._ctk_images[0] is not None
        viewer.clear()
        gui_app.update()
        assert viewer._ctk_images[0] is None
        assert viewer.original_image_label.cget("text") == "Open an image to preview"


def test_mount_control_panel_replaces_placeholder(gui_app):
    import customtkinter as ctk

    panel = ctk.CTkFrame(gui_app.sidebar_content)
    gui_app.mount_control_panel(panel)
    gui_app.update()
    assert gui_app.sidebar_placeholder.winfo_exists() == 0
    assert panel.winfo_exists() == 1


@pytest.mark.xfail(
    strict=True,
    reason=(
        "Known defect (Member 2): to_ctk_image caps scale at 1.0, so viewer "
        "zoom above 100% cannot enlarge the image even though MAX_ZOOM=4.0."
    ),
)
def test_viewer_zoom_above_100_percent_enlarges_image(gui_app):
    image = np.zeros((40, 40, 3), dtype=np.uint8)
    viewer = gui_app.viewer
    viewer.set_images(image, image)
    gui_app.update()
    base_width = viewer._ctk_images[0]._size[0]

    viewer.zoom_in()
    gui_app.update()

    assert viewer._ctk_images[0]._size[0] > base_width
