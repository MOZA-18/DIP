import customtkinter as ctk
from src.core.pipeline import ImagePipeline


class DIPStudioApp(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Spatial Domain Image Enhancement Studio")
        self.geometry("1280x760")
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.pipeline = ImagePipeline()

        lbl = ctk.CTkLabel(
            self,
            text="DIP Studio Core Ready — Waiting for GUI Modules (Roles 2 & 3)",
            font=ctk.CTkFont(size=18, weight="bold"),
        )
        lbl.pack(expand=True)
