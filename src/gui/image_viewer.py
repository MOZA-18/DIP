"""Resizable side-by-side image viewer with zoom and fit controls."""

from __future__ import annotations

import customtkinter as ctk
import numpy as np

from src.core.image_io import to_ctk_image


class ImageViewer(ctk.CTkFrame):
    """Display original and processed arrays without doing pixel conversions here."""

    MIN_ZOOM = 0.2
    MAX_ZOOM = 4.0
    ZOOM_STEP = 1.25

    def __init__(self, master, **kwargs) -> None:
        super().__init__(master, **kwargs)
        self.original: np.ndarray | None = None
        self.processed: np.ndarray | None = None
        self.zoom = 1.0
        self._fit_to_screen = True
        self._resize_job: str | None = None
        self._ctk_images: list[ctk.CTkImage | None] = [None, None]

        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure((0, 1), weight=1)

        controls = ctk.CTkFrame(self, fg_color="transparent")
        controls.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(4, 8))
        controls.grid_columnconfigure(1, weight=1)
        self.zoom_out_button = ctk.CTkButton(controls, text="−", width=36, command=self.zoom_out)
        self.zoom_out_button.grid(row=0, column=0, padx=(4, 4))
        self.zoom_label = ctk.CTkLabel(controls, text="Fit to screen", width=100)
        self.zoom_label.grid(row=0, column=1, sticky="w")
        self.zoom_in_button = ctk.CTkButton(controls, text="+", width=36, command=self.zoom_in)
        self.zoom_in_button.grid(row=0, column=2, padx=4)
        self.fit_button = ctk.CTkButton(controls, text="Fit", width=64, command=self.fit_to_screen)
        self.fit_button.grid(row=0, column=3, padx=(4, 4))

        self.original_panel, self.original_image_label = self._make_panel("Original")
        self.processed_panel, self.processed_image_label = self._make_panel("Processed")
        self.original_panel.grid(row=1, column=0, sticky="nsew", padx=(4, 5), pady=4)
        self.processed_panel.grid(row=1, column=1, sticky="nsew", padx=(5, 4), pady=4)

        self.bind("<Configure>", self._on_resize, add="+")

    def _make_panel(self, title: str) -> tuple[ctk.CTkFrame, ctk.CTkLabel]:
        panel = ctk.CTkFrame(self)
        panel.grid_rowconfigure(1, weight=1)
        panel.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(panel, text=title, font=ctk.CTkFont(size=14, weight="bold")).grid(
            row=0, column=0, sticky="w", padx=10, pady=(8, 4)
        )
        image_label = ctk.CTkLabel(
            panel,
            text="Open an image to preview",
            fg_color=("gray90", "gray17"),
            corner_radius=6,
        )
        image_label.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 8))
        return panel, image_label

    def set_images(
        self,
        original: np.ndarray | None,
        processed: np.ndarray | None,
    ) -> None:
        """Set the source arrays and redraw both previews."""
        self.original = original
        self.processed = processed
        self._render_images()

    def clear(self) -> None:
        self.set_images(None, None)

    def zoom_in(self) -> None:
        self._set_zoom(min(self.MAX_ZOOM, self.zoom * self.ZOOM_STEP))

    def zoom_out(self) -> None:
        self._set_zoom(max(self.MIN_ZOOM, self.zoom / self.ZOOM_STEP))

    def fit_to_screen(self) -> None:
        self.zoom = 1.0
        self._fit_to_screen = True
        self._update_zoom_label()
        self._render_images()

    def _set_zoom(self, zoom: float) -> None:
        self.zoom = zoom
        self._fit_to_screen = False
        self._update_zoom_label()
        self._render_images()

    def _update_zoom_label(self) -> None:
        self.zoom_label.configure(text="Fit to screen" if self._fit_to_screen else f"{self.zoom:.0%}")

    def _on_resize(self, _event=None) -> None:
        if self._resize_job is not None:
            self.after_cancel(self._resize_job)
        self._resize_job = self.after(80, self._handle_resize)

    def _handle_resize(self) -> None:
        self._resize_job = None
        self._render_images()

    def _render_images(self) -> None:
        for index, (image, label) in enumerate(
            (
                (self.original, self.original_image_label),
                (self.processed, self.processed_image_label),
            )
        ):
            if image is None:
                # CTkLabel.configure(image=None) updates its own state but does
                # not clear the underlying tkinter.Label image option.  Clear
                # it explicitly, then release the CTkImage reference; otherwise
                # the next render references a deleted Tk image ("pyimageN").
                label._label.configure(image="")
                label.configure(image=None, text="Open an image to preview")
                self._ctk_images[index] = None
                continue

            width = max(1, label.winfo_width() - 20)
            height = max(1, label.winfo_height() - 20)
            if self._fit_to_screen:
                max_size = (width, height)
            else:
                max_size = (max(1, int(width * self.zoom)), max(1, int(height * self.zoom)))
            display_image = to_ctk_image(image, max_size=max_size)
            # Keep the previous CTkImage alive until the label has switched.
            label.configure(image=display_image, text="")
            self._ctk_images[index] = display_image
