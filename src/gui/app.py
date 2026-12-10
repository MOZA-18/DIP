"""Main application window for the spatial enhancement studio."""

from __future__ import annotations

import tkinter as tk
from tkinter import filedialog, messagebox
from pathlib import Path
from typing import Any

import customtkinter as ctk

from src.core import image_io
from src.core.pipeline import ImagePipeline
from src.gui.control_panel import ControlPanel
from src.gui.histogram_panel import HistogramPanel
from src.gui.image_viewer import ImageViewer


class DIPStudioApp(ctk.CTk):
    """Application shell that coordinates the viewer and image pipeline."""

    def __init__(self) -> None:
        super().__init__()
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.title("Spatial Domain Image Enhancement Studio")
        self.geometry("1440x900")
        self.minsize(900, 620)

        self.pipeline = ImagePipeline()
        self._image_path: str | None = None
        self._theme_is_dark = True

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        self.grid_rowconfigure(2, weight=0)

        self._build_toolbar()
        self._build_workspace()
        self._build_status_bar()
        self._refresh_actions()

    def _build_toolbar(self) -> None:
        toolbar = ctk.CTkFrame(self, corner_radius=0)
        toolbar.grid(row=0, column=0, sticky="ew")
        toolbar.grid_columnconfigure(7, weight=1)
        self.toolbar = toolbar

        buttons = (
            ("Open", self.open_image),
            ("Save", self.save_image),
            ("Reset", self.reset_image),
            ("Undo", self.undo),
            ("Redo", self.redo),
        )
        self._action_buttons: dict[str, ctk.CTkButton] = {}
        for column, (label, command) in enumerate(buttons):
            button = ctk.CTkButton(toolbar, text=label, width=78, command=command)
            button.grid(row=0, column=column, padx=(10 if column == 0 else 4, 4), pady=10)
            self._action_buttons[label] = button

        self.theme_button = ctk.CTkButton(
            toolbar, text="Light theme", width=110, command=self.toggle_theme
        )
        self.theme_button.grid(row=0, column=8, padx=12, pady=10)

    def _build_workspace(self) -> None:
        workspace = ctk.CTkFrame(self, fg_color="transparent")
        workspace.grid(row=1, column=0, sticky="nsew", padx=12, pady=(10, 8))
        workspace.grid_rowconfigure(0, weight=1)
        workspace.grid_columnconfigure(1, weight=1)
        workspace.grid_columnconfigure(2, weight=0)
        self.workspace = workspace

        self.sidebar_slot = ctk.CTkFrame(workspace, width=320)
        self.sidebar_slot.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        self.sidebar_slot.grid_propagate(False)
        self.sidebar_slot.grid_columnconfigure(0, weight=1)
        self.sidebar_slot.grid_rowconfigure(1, weight=1)
        ctk.CTkLabel(
            self.sidebar_slot, text="Controls", font=ctk.CTkFont(size=15, weight="bold")
        ).grid(row=0, column=0, sticky="w", padx=12, pady=(12, 6))
        self.sidebar_content = ctk.CTkFrame(self.sidebar_slot, fg_color="transparent")
        self.sidebar_content.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 8))

        self.viewer = ImageViewer(workspace)
        self.viewer.grid(row=0, column=1, sticky="nsew")

        self.histogram_slot = ctk.CTkFrame(workspace, width=330)
        self.histogram_slot.grid(row=0, column=2, sticky="nsew", padx=(10, 0))
        self.histogram_slot.grid_propagate(False)
        self.histogram_slot.grid_columnconfigure(0, weight=1)
        self.histogram_slot.grid_rowconfigure(1, weight=1)
        ctk.CTkLabel(
            self.histogram_slot, text="Histograms", font=ctk.CTkFont(size=15, weight="bold")
        ).grid(row=0, column=0, sticky="w", padx=12, pady=(12, 6))
        self.histogram_content = ctk.CTkFrame(self.histogram_slot, fg_color="transparent")
        self.histogram_content.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 8))

        self.sidebar_placeholder = self._placeholder(
            self.sidebar_content, "Member 3 controls mount here", "sidebar"
        )
        self.histogram_placeholder = self._placeholder(
            self.histogram_content, "Member 3 histograms mount here", "histogram"
        )

        self.control_panel = ControlPanel(self.sidebar_content, apply_operation=self.apply_operation)
        self.mount_control_panel(self.control_panel)

        self.histogram_panel = HistogramPanel(self.histogram_content)
        self.mount_histogram_panel(self.histogram_panel)

    @staticmethod
    def _placeholder(parent: ctk.CTkFrame, text: str, name: str) -> ctk.CTkLabel:
        label = ctk.CTkLabel(parent, text=text, wraplength=220, text_color=("gray45", "gray70"))
        label.pack(expand=True, fill="both", padx=10, pady=10)
        label._mount_placeholder_name = name  # type: ignore[attr-defined]
        return label

    def mount_control_panel(self, widget: Any) -> None:
        """Replace the controls placeholder with Member 3's widget."""
        self.sidebar_placeholder.destroy()
        widget.pack(expand=True, fill="both")

    def mount_histogram_panel(self, widget: Any) -> None:
        """Replace the histogram placeholder with Member 3's widget."""
        self.histogram_placeholder.destroy()
        widget.pack(expand=True, fill="both")

    def _build_status_bar(self) -> None:
        self.status_var = tk.StringVar(value="Open an image to get started")
        self.status_bar = ctk.CTkLabel(self, textvariable=self.status_var, anchor="w")
        self.status_bar.grid(row=2, column=0, sticky="ew", padx=14, pady=(0, 8))

    def open_image(self) -> None:
        path = filedialog.askopenfilename(
            title="Open image",
            filetypes=[
                ("Image files", "*.png *.jpg *.jpeg *.bmp *.tif *.tiff"),
                ("All files", "*.*"),
            ],
        )
        if not path:
            return
        try:
            image = image_io.load_image(path)
            self.pipeline.load(image)
        except (OSError, ValueError) as exc:
            messagebox.showerror("Could not open image", str(exc), parent=self)
            return

        self._image_path = path
        self._refresh_image()

    def save_image(self) -> None:
        if self.pipeline.current is None:
            return
        suggested = f"{Path(self._image_path).stem}_processed.png" if self._image_path else "processed.png"
        path = filedialog.asksaveasfilename(
            title="Save processed image",
            initialfile=suggested,
            defaultextension=".png",
            filetypes=[("PNG", "*.png"), ("JPEG", "*.jpg *.jpeg"), ("TIFF", "*.tif *.tiff"), ("BMP", "*.bmp")],
        )
        if not path:
            return
        try:
            image_io.save_image(path, self.pipeline.current)
        except (OSError, ValueError) as exc:
            messagebox.showerror("Could not save image", str(exc), parent=self)
            return
        self.status_var.set(f"Saved {Path(path).name}")

    def reset_image(self) -> None:
        if self.pipeline.reset() is not None:
            self._refresh_image()

    def undo(self) -> None:
        if self.pipeline.can_undo:
            self.pipeline.undo()
            self._refresh_image()

    def redo(self) -> None:
        if self.pipeline.can_redo:
            self.pipeline.redo()
            self._refresh_image()

    def toggle_theme(self) -> None:
        self._theme_is_dark = not self._theme_is_dark
        ctk.set_appearance_mode("dark" if self._theme_is_dark else "light")
        self.theme_button.configure(text="Light theme" if self._theme_is_dark else "Dark theme")

    def apply_operation(self, func, *args, step_name: str | None = None, **kwargs):
        """Adapter for control widgets: run an operation through the core pipeline."""
        result = self.pipeline.apply(func, *args, step_name=step_name, **kwargs)
        self._refresh_image()
        return result

    def _refresh_image(self) -> None:
        self.viewer.set_images(self.pipeline.original, self.pipeline.current)
        self.histogram_panel.set_images(self.pipeline.original, self.pipeline.current)
        if self.pipeline.current is None:
            self.status_var.set("Open an image to get started")
        else:
            info = image_io.get_image_info(self.pipeline.current)
            operations = " → ".join(self.pipeline.history) or "Original"
            name = Path(self._image_path).name if self._image_path else "Image"
            self.status_var.set(
                f"{name}  |  {info['width']} × {info['height']}  |  {info['mode']}  |  {operations}"
            )
        self._refresh_actions()

    def _refresh_actions(self) -> None:
        has_image = self.pipeline.has_image
        self._action_buttons["Save"].configure(state="normal" if has_image else "disabled")
        self._action_buttons["Reset"].configure(state="normal" if has_image else "disabled")
        self._action_buttons["Undo"].configure(state="normal" if self.pipeline.can_undo else "disabled")
        self._action_buttons["Redo"].configure(state="normal" if self.pipeline.can_redo else "disabled")