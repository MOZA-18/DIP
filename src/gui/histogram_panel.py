"""Embedded before/after intensity histogram widget."""

from __future__ import annotations

from typing import Any

import customtkinter as ctk
import numpy as np
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure


class HistogramPanel(ctk.CTkFrame):
    """Render luminance histograms for the original and processed images."""

    def __init__(self, master: Any, **kwargs: Any) -> None:
        super().__init__(master, fg_color="transparent", **kwargs)
        self.figure = Figure(figsize=(3.1, 5.4), dpi=100)
        self.original_axes, self.processed_axes = self.figure.subplots(2, 1)
        self.figure.subplots_adjust(hspace=0.65, left=0.18, right=0.96, top=0.94, bottom=0.08)
        self.canvas = FigureCanvasTkAgg(self.figure, master=self)
        self.canvas.get_tk_widget().pack(expand=True, fill="both")
        self.set_images(None, None)

    @staticmethod
    def _luminance(image: np.ndarray) -> np.ndarray:
        if image.ndim == 2:
            return image
        return np.rint(0.299 * image[..., 0] + 0.587 * image[..., 1] + 0.114 * image[..., 2]).astype(np.uint8)

    def _draw_histogram(self, axes: Any, image: np.ndarray | None, title: str) -> None:
        axes.clear()
        axes.set_title(title, fontsize=10)
        axes.set_xlim(0, 255)
        axes.set_xlabel("Intensity", fontsize=8)
        axes.set_ylabel("Pixels", fontsize=8)
        axes.tick_params(labelsize=7)
        if image is None:
            axes.text(0.5, 0.5, "No image", transform=axes.transAxes, ha="center", va="center")
            return
        counts = np.bincount(self._luminance(image).ravel(), minlength=256)
        axes.plot(np.arange(256), counts, color="#3a7ebf", linewidth=1)
        axes.fill_between(np.arange(256), counts, color="#3a7ebf", alpha=0.2)

    def set_images(self, original: np.ndarray | None, processed: np.ndarray | None) -> None:
        """Update both plots from grayscale or RGB ``uint8`` image arrays."""
        self._draw_histogram(self.original_axes, original, "Original")
        self._draw_histogram(self.processed_axes, processed, "Processed")
        self.canvas.draw_idle()

    def update_images(self, original: np.ndarray | None, processed: np.ndarray | None) -> None:
        """Alias kept for callers that describe the operation as an update."""
        self.set_images(original, processed)
