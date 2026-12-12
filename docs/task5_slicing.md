# Task 5 — Slicing & Thresholding (`src/algorithms/slicing.py`)

Concise developer reference for integrating Task 5 into the GUI (`src/gui/`), pipeline (`src/core/pipeline.py`), and QA suite (`tests/`).

## Overview

`src/algorithms/slicing.py` implements all **Point Processing II** algorithms in pure NumPy (no `customtkinter`, `matplotlib`, or `cv2` shortcuts). Every public function:
- Accepts a `np.uint8` array of shape `(H, W)` (grayscale) or `(H, W, 3)` (RGB).
- Returns a new `np.uint8` array of the exact same shape without mutating the input (safe for `ImagePipeline` Undo/Redo).
- Runs fully vectorized (no Python pixel loops).

---

## API Reference

| Function | Signature & Defaults | RGB Strategy | Output Behaviour |
| :--- | :--- | :--- | :--- |
| `intensity_slice` | `(image, lower, upper, mode="binary")` | BT.601 luminance | `255` where `lower <= lum <= upper`; `0` (`"binary"`) or original pixels (`"preserve"`) outside |
| `extract_bit_plane` | `(image, plane)` (`0..7`) | Per-channel bits | Binary `0` / `255` view of bit `plane` (`0` = LSB, `7` = MSB) |
| `reconstruct_from_planes` | `(image, planes)` (iterable of `0..7`) | Per-channel bits | Image keeping only bits in `planes` (`range(8)` = exact identity, `[]` = all `0`) |
| `global_threshold` | `(image, threshold)` (`0..255`) | BT.601 luminance | `255` where `lum > threshold`, else `0` |
| `otsu_threshold` | `(image)` | BT.601 luminance | Automatic global threshold maximizing between-class variance |
| `adaptive_threshold` | `(image, block_size=11, c=2.0)` | BT.601 luminance | `255` where `lum > local_mean - c`, else `0` (`block_size` odd `>= 3`) |

---

## Quick Usage

```python
from src.algorithms.slicing import (
    adaptive_threshold,
    extract_bit_plane,
    global_threshold,
    intensity_slice,
    otsu_threshold,
    reconstruct_from_planes,
)

# Intensity slicing
band_mask = intensity_slice(img, lower=100, upper=150, mode="binary")
band_hl   = intensity_slice(img, lower=100, upper=150, mode="preserve")

# Bit-plane slicing
msb_plane = extract_bit_plane(img, plane=7)
rebuilt   = reconstruct_from_planes(img, planes=[7, 6, 5])

# Thresholding
bw_fixed  = global_threshold(img, threshold=128)
bw_auto   = otsu_threshold(img)
bw_local  = adaptive_threshold(img, block_size=11, c=2.0)
```

---

## Key Implementation Notes

- **Speckle-free RGB handling:** Intensity slicing and thresholding convert RGB to a single 2D ITU-R BT.601 luminance map (`0.299 R + 0.587 G + 0.114 B`) before masking, so each RGB pixel becomes pure white `(255, 255, 255)` or black `(0, 0, 0)` (or keeps its original RGB in `"preserve"` mode) with no channel-level colour speckles.
- **Fast bit-plane reconstruction:** Selected plane indices are OR-ed into one 8-bit mask (`bitmask |= 1 << plane`) and applied in a single `image & np.uint8(bitmask)` operation, making reconstruction invariant to duplicate or unordered indices.
- **Vectorized Otsu thresholding:** Uses `np.bincount` + `np.cumsum` to evaluate between-class variance across all `0..255` thresholds simultaneously, with a `denom > 0` guard so uniform images never trigger divide-by-zero warnings.
- **Constant-time windowing for adaptive thresholding:** Builds a `float64` 2D summed-area table (integral image) over edge-padded luminance, computing every `block_size x block_size` mean in $\mathcal{O}(1)$ per pixel regardless of `block_size`.

---

## Validation & Math Reference

- Invalid image types, non-`uint8` dtypes, invalid shapes, booleans passed as integers, out-of-range bounds/planes/thresholds, even or `< 3` `block_size`, non-finite `c`, and strings/non-iterables passed to `reconstruct_from_planes` raise explicit `TypeError` or `ValueError`.
- See [math_formulas.md](./math_formulas.md) for the mathematical equations behind each method.
