"""Shared pytest fixtures for the DIP QA suite.

The fixtures only build small deterministic NumPy arrays.  No image-processing
logic is duplicated here: expected values are calculated independently inside
the individual tests.
"""

from __future__ import annotations

import numpy as np
import pytest


@pytest.fixture
def gray_image() -> np.ndarray:
    """A small 2-D uint8 image containing boundary values."""
    return np.array(
        [
            [0, 10, 50, 100, 150, 200, 250, 255],
            [255, 250, 200, 150, 100, 50, 10, 0],
        ],
        dtype=np.uint8,
    )


@pytest.fixture
def rgb_image() -> np.ndarray:
    """A small RGB image with primaries, a secondary and neutral pixels."""
    return np.array(
        [
            [[255, 0, 0], [0, 255, 0], [0, 0, 255], [255, 255, 0]],
            [[0, 255, 255], [255, 0, 255], [128, 128, 128], [10, 20, 30]],
        ],
        dtype=np.uint8,
    )


@pytest.fixture(scope="session")
def _gui_app_session():
    """Create one real ``DIPStudioApp`` for the whole GUI test session.

    Creating and destroying many Tk interpreters in one process is unstable on
    some Windows Python installations (Tcl library lookup failures).  A single
    long-lived interpreter is therefore used and reset between tests.  If Tk
    cannot open a display, GUI tests are skipped rather than failed.
    """
    tkinter = pytest.importorskip("tkinter")
    try:
        probe = tkinter.Tk()
        probe.withdraw()
        probe.destroy()
    except tkinter.TclError as exc:  # pragma: no cover - environment dependent
        pytest.skip(f"Tk display unavailable: {exc}")

    from src.gui.app import DIPStudioApp

    app = DIPStudioApp()
    app.withdraw()
    app.update_idletasks()
    try:
        yield app
    finally:
        # Cancel delayed CustomTkinter callbacks before tearing down Tcl.
        try:
            for after_id in app.tk.call("after", "info"):
                app.after_cancel(after_id)
        except Exception:  # pragma: no cover - defensive teardown
            pass
        try:
            app.destroy()
        except Exception:  # pragma: no cover - defensive teardown
            pass


@pytest.fixture
def gui_app(_gui_app_session):
    """Reset the shared real app to a clean state for each test."""
    from src.core.pipeline import ImagePipeline

    app = _gui_app_session
    app.pipeline = ImagePipeline()
    app._image_path = None
    app.status_var.set("Open an image to get started")
    app.viewer.clear()
    app.viewer.zoom = 1.0
    app.viewer._fit_to_screen = True
    app.viewer._update_zoom_label()
    app._refresh_actions()
    app.update_idletasks()
    yield app
