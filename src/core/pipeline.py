from typing import Callable
import numpy as np


class ImagePipeline:
    def __init__(self) -> None:
        self.original: np.ndarray | None = None
        self.current: np.ndarray | None = None
        self.undo_stack: list[tuple[np.ndarray, list[str]]] = []
        self.redo_stack: list[tuple[np.ndarray, list[str]]] = []
        self.history: list[str] = []

    @property
    def has_image(self) -> bool:
        return self.current is not None

    @property
    def can_undo(self) -> bool:
        return len(self.undo_stack) > 0

    @property
    def can_redo(self) -> bool:
        return len(self.redo_stack) > 0

    def load(self, img: np.ndarray) -> None:
        self.original = img.copy()
        self.current = img.copy()
        self.undo_stack.clear()
        self.redo_stack.clear()
        self.history.clear()

    def apply(
        self,
        func: Callable[..., np.ndarray],
        *args,
        step_name: str | None = None,
        **kwargs,
    ) -> np.ndarray:
        if self.current is None:
            raise RuntimeError("No image loaded")

        res = func(self.current.copy(), *args, **kwargs)

        if not isinstance(res, np.ndarray):
            raise TypeError(f"{func.__name__} must return np.ndarray")
        if res.shape != self.current.shape:
            raise ValueError(f"{func.__name__} altered shape: {self.current.shape} -> {res.shape}")
        if res.dtype != np.uint8:
            res = np.clip(res, 0, 255).astype(np.uint8)

        self.undo_stack.append((self.current.copy(), self.history.copy()))
        self.redo_stack.clear()
        self.current = res
        self.history.append(step_name or func.__name__)
        return self.current

    def undo(self) -> np.ndarray | None:
        if not self.can_undo or self.current is None:
            return self.current
        self.redo_stack.append((self.current.copy(), self.history.copy()))
        self.current, self.history = self.undo_stack.pop()
        return self.current

    def redo(self) -> np.ndarray | None:
        if not self.can_redo or self.current is None:
            return self.current
        self.undo_stack.append((self.current.copy(), self.history.copy()))
        self.current, self.history = self.redo_stack.pop()
        return self.current

    def reset(self) -> np.ndarray | None:
        if self.original is None or self.current is None:
            return None
        self.undo_stack.append((self.current.copy(), self.history.copy()))
        self.redo_stack.clear()
        self.current = self.original.copy()
        self.history.clear()
        return self.current
