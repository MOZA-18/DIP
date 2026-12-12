"""Tabbed controls for applying image-processing operations.

The panel deliberately contains no image-processing implementation.  Its
``apply_operation`` callback is normally ``DIPStudioApp.apply_operation``;
that keeps history, undo/redo, and rendering owned by the application shell.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import customtkinter as ctk


ApplyOperation = Callable[..., Any]


class ControlPanel(ctk.CTkFrame):
    """A compact tabbed sidebar of algorithm parameters and apply buttons."""

    def __init__(self, master: Any, apply_operation: ApplyOperation | None = None, **kwargs: Any) -> None:
        super().__init__(master, fg_color="transparent", **kwargs)
        self._apply_operation = apply_operation
        self._value_labels: dict[str, ctk.CTkLabel] = {}

        self.tabs = ctk.CTkTabview(self)
        self.tabs._segmented_button.configure(font=ctk.CTkFont(size=11))
        self.tabs.pack(expand=True, fill="both")
        for name in ("Point", "Histogram", "Smoothing", "Sharpening", "Noise"):
            self.tabs.add(name)

        self._build_point_tab()
        self._build_histogram_tab()
        self._build_smoothing_tab()
        self._build_sharpening_tab()
        self._build_noise_tab()

    def set_apply_operation(self, callback: ApplyOperation) -> None:
        """Set the pipeline callback used when an Apply button is pressed."""
        self._apply_operation = callback

    def _tab_body(self, name: str) -> ctk.CTkScrollableFrame:
        body = ctk.CTkScrollableFrame(self.tabs.tab(name), fg_color="transparent")
        body.pack(expand=True, fill="both")
        return body

    def _section(self, tab: Any, title: str) -> ctk.CTkFrame:
        frame = ctk.CTkFrame(tab)
        frame.pack(fill="x", padx=4, pady=(8, 0))
        ctk.CTkLabel(frame, text=title, font=ctk.CTkFont(size=13, weight="bold")).pack(
            anchor="w", padx=10, pady=(8, 4)
        )
        return frame

    def _slider(
        self, parent: ctk.CTkFrame, key: str, label: str, minimum: float, maximum: float,
        value: float, steps: int | None = None,
    ) -> ctk.CTkSlider:
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", padx=10, pady=(2, 2))
        ctk.CTkLabel(row, text=label).pack(side="left")
        value_label = ctk.CTkLabel(row, text="", width=48, anchor="e")
        value_label.pack(side="right")
        self._value_labels[key] = value_label

        def update(raw: float) -> None:
            shown = str(int(round(raw))) if steps else f"{raw:.2f}"
            value_label.configure(text=shown)

        slider = ctk.CTkSlider(parent, from_=minimum, to=maximum, command=update, number_of_steps=steps)
        slider.pack(fill="x", padx=10, pady=(0, 8))
        slider.set(value)
        update(value)
        return slider

    @staticmethod
    def _button(parent: ctk.CTkFrame, text: str, command: Callable[[], None]) -> None:
        ctk.CTkButton(parent, text=text, command=command).pack(fill="x", padx=10, pady=(4, 10))

    def _apply(self, module: str, function: str, *args: Any, step_name: str | None = None, **kwargs: Any) -> None:
        """Import an algorithm only when requested and pass it to the app pipeline."""
        if self._apply_operation is None:
            return
        try:
            imported = __import__(f"src.algorithms.{module}", fromlist=[function])
            operation = getattr(imported, function)
            self._apply_operation(operation, *args, step_name=step_name or function, **kwargs)
        except (AttributeError, ImportError, RuntimeError, TypeError, ValueError) as exc:
            # The surrounding app owns user-facing status/error presentation.
            if hasattr(self.master, "status_var"):
                self.master.status_var.set(f"Could not apply {step_name or function}: {exc}")

    def _build_point_tab(self) -> None:
        tab = self._tab_body("Point")
        intensity = self._section(tab, "Intensity transforms")
        self._button(intensity, "Apply negative", lambda: self._apply("intensity", "negative"))
        self._button(intensity, "Apply log transform", lambda: self._apply("intensity", "log_transform"))
        self.gamma_slider = self._slider(intensity, "gamma", "Gamma", 0.1, 5.0, 1.0)
        self._button(intensity, "Apply gamma", lambda: self._apply(
            "intensity", "gamma_correction", self.gamma_slider.get(), step_name="gamma correction"
        ))
        self._button(intensity, "Contrast stretching", lambda: self._apply(
            "intensity", "contrast_stretching", step_name="contrast stretching"
        ))

        slicing = self._section(tab, "Thresholding")
        self.threshold_slider = self._slider(slicing, "threshold", "Threshold", 0, 255, 127, 255)
        self._button(slicing, "Apply threshold", lambda: self._apply(
            "slicing", "global_threshold", int(round(self.threshold_slider.get())), step_name="threshold"
        ))
        self.slice_lower_slider = self._slider(slicing, "slice_lower", "Slice lower", 0, 255, 80, 255)
        self.slice_upper_slider = self._slider(slicing, "slice_upper", "Slice upper", 0, 255, 160, 255)
        self._button(slicing, "Intensity slice", lambda: self._apply(
            "slicing", "intensity_slice",
            int(round(self.slice_lower_slider.get())),
            max(
                int(round(self.slice_lower_slider.get())),
                int(round(self.slice_upper_slider.get())),
            ),
            step_name="intensity slice",
        ))
        self.bit_plane_slider = self._slider(slicing, "bit_plane", "Bit plane", 0, 7, 7, 7)
        self._button(slicing, "Extract bit plane", lambda: self._apply(
            "slicing", "extract_bit_plane", int(round(self.bit_plane_slider.get())), step_name="extract bit plane"
        ))
        self._button(slicing, "Reconstruct from planes", lambda: self._apply(
            "slicing", "reconstruct_from_planes", [int(round(self.bit_plane_slider.get()))],
            step_name="reconstruct from planes"
        ))
        self._button(slicing, "Otsu threshold", lambda: self._apply(
            "slicing", "otsu_threshold", step_name="Otsu threshold"
        ))
        self._button(slicing, "Adaptive threshold", lambda: self._apply(
            "slicing", "adaptive_threshold", step_name="adaptive threshold"
        ))

    def _build_histogram_tab(self) -> None:
        tab = self._tab_body("Histogram")
        frame = self._section(tab, "Histogram enhancement")
        self._button(frame, "Equalize histogram", lambda: self._apply(
            "histogram", "histogram_equalization", step_name="histogram equalization"
        ))

    def _build_smoothing_tab(self) -> None:
        tab = self._tab_body("Smoothing")
        frame = self._section(tab, "Spatial smoothing")
        self.kernel_menu = ctk.CTkOptionMenu(frame, values=["3", "5", "7"])
        self.kernel_menu.set("3")
        ctk.CTkLabel(frame, text="Kernel size").pack(anchor="w", padx=10, pady=(2, 0))
        self.kernel_menu.pack(fill="x", padx=10, pady=(2, 6))
        for label, function in (("Box filter", "box_filter"), ("Gaussian filter", "gaussian_filter"),
                                ("Median filter", "median_filter"), ("Min filter", "min_filter"),
                                ("Max filter", "max_filter")):
            self._button(frame, label, lambda f=function, name=label: self._apply(
                "smoothing", f, int(self.kernel_menu.get()), step_name=name.lower()
            ))

    def _build_sharpening_tab(self) -> None:
        tab = self._tab_body("Sharpening")
        frame = self._section(tab, "Edge enhancement")
        self.sharpen_amount_slider = self._slider(frame, "sharpen_amount", "Amount", 0.1, 5.0, 1.0)
        # These names match the project contract; unavailable modules simply remain inert until merged.
        self._button(frame, "Unsharp masking", lambda: self._apply(
            "sharpening", "unsharp_masking", self.sharpen_amount_slider.get(), step_name="unsharp masking"
        ))
        self.high_boost_slider = self._slider(frame, "high_boost", "Boost factor", 1.0, 5.0, 1.5)
        self._button(frame, "High-boost", lambda: self._apply(
            "sharpening", "high_boost_filtering", self.high_boost_slider.get(), step_name="high-boost"
        ))
        self._button(frame, "Laplacian sharpening", lambda: self._apply(
            "sharpening", "laplacian_sharpening", step_name="Laplacian sharpening"
        ))
        self._button(frame, "Sobel sharpening", lambda: self._apply(
            "sharpening", "sobel_sharpening", step_name="Sobel sharpening"
        ))
        self._button(frame, "Prewitt sharpening", lambda: self._apply(
            "sharpening", "prewitt_sharpening", step_name="Prewitt sharpening"
        ))

    def _build_noise_tab(self) -> None:
        tab = self._tab_body("Noise")
        frame = self._section(tab, "Noise and denoising")
        self.noise_amount_slider = self._slider(frame, "noise_amount", "Amount", 0.01, 0.50, 0.10)
        self._button(frame, "Salt & pepper noise", lambda: self._apply(
            "noise", "add_salt_pepper_noise", amount=self.noise_amount_slider.get(), step_name="salt & pepper noise"
        ))
        self._button(frame, "Gaussian noise", lambda: self._apply(
            "noise", "add_gaussian_noise", step_name="Gaussian noise"
        ))
        self._button(frame, "Speckle noise", lambda: self._apply(
            "noise", "add_speckle_noise", step_name="speckle noise"
        ))
        self._button(frame, "Bilateral filter", lambda: self._apply(
            "noise", "bilateral_filter", step_name="bilateral filter"
        ))