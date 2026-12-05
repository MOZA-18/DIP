# Task 5 — Point Processing II: Slicing & Thresholding

> A beginner-friendly guide for the owner of `src/algorithms/slicing.py`.
> Written to be shared with teammates and used as presentation notes.

---

## 1. The big picture

A digital image is just a **grid of numbers**. Each number is the brightness of one
**pixel**. For an 8-bit image, every number is an integer from `0` (black) to `255`
(white).

The project splits image processing into two worlds:

| World | What it does | Example |
| :--- | :--- | :--- |
| **Spatial domain** | Changes pixel values directly, using the pixel and its neighbours | "Make every dark pixel black" |
| **Frequency domain** | Changes the image after a Fourier transform | (not part of this project) |

**Task 5 lives in the spatial domain.** More precisely, it is **point processing**:
every output pixel depends **only on the input pixel at the same position**
(no neighbours involved). That makes your algorithms simple, fast, and easy to test.

Think of it as a **rule applied to every pixel independently**:

```text
input pixel value  ──►  [ your rule ]  ──►  output pixel value
```

A **lookup table (LUT)** is the mental model: for each of the 256 possible input
values, you decide the output value once. NumPy lets us apply that rule to the whole
image at the same time, without writing a loop over pixels.

---

## 2. Vocabulary you need

| Term | Meaning |
| :--- | :--- |
| **Pixel** | One cell of the image grid. |
| **Grayscale image** | 2D array, shape `(H, W)`. One number per pixel. |
| **RGB image** | 3D array, shape `(H, W, 3)`. Three numbers per pixel (Red, Green, Blue). |
| **`uint8`** | NumPy's unsigned 8-bit integer: whole numbers `0…255`. "Unsigned" = no negatives. |
| **Binary image** | An image containing only two values, usually `0` and `255`. |
| **Intensity / gray level** | The brightness value of a pixel, `0…255`. |
| **Mask** | A true/false array used to select pixels. In NumPy: a boolean array. |
| **Bit plane** | One "layer" of the 8 bits that make up a pixel value. |
| **Threshold** | A cut-off value that separates "dark" from "bright". |
| **Vectorization** | Doing math on whole arrays at once instead of pixel-by-pixel loops. |
| **Overflow** | When a number goes past 255 and wraps around to 0 (a classic bug). |

---

## 3. Your three deliverables

The README assigns you three features. Here is what each one actually means.

### 3.1 Intensity slicing (gray-level slicing)

**Goal:** highlight (or isolate) the pixels whose brightness falls inside a chosen
band `[A, B]`.

Example: in a medical X-ray you want to highlight tissue with density between 120
and 160, and ignore everything else.

There are two presentation modes:

| Mode | Rule | Result |
| :--- | :--- | :--- |
| **Binary** | `255` inside the band, `0` outside | Pure black & white mask |
| **Background-preserving** | `255` inside the band, keep the original pixel outside | Highlighted band on top of the normal image |

Mathematics (for input pixel `r`):

```text
Binary:               s = 255                if A <= r <= B
                      s = 0                  otherwise

Background-preserving: s = 255               if A <= r <= B
                       s = r                 otherwise
```

Concrete example with band `[100, 150]`:

| Input pixel | Binary output | Background-preserving output |
| :---: | :---: | :---: |
| 50 | 0 | 50 |
| 100 | 255 | 255 |
| 130 | 255 | 255 |
| 150 | 255 | 255 |
| 200 | 0 | 200 |

> **Why this matters in the demo:** binary mode proves you understand the band
> selection; background-preserving mode looks far better on a real photo because
> the context stays visible.

### 3.2 Bit-plane slicing

Every `uint8` pixel is 8 bits. For example `r = 156` is:

```text
156 = 128 + 16 + 8 + 4
    = 1 0 0 1 1 1 0 0
      │ │ │ │ │ │ │ └── bit 0 (least significant, LSB)
      │ │ │ │ │ │ └──── bit 1
      │ │ │ │ │ └────── bit 2
      │ │ │ │ └──────── bit 3
      │ │ │ └────────── bit 4
      │ │ └──────────── bit 5
      │ └────────────── bit 6
      └──────────────── bit 7 (most significant, MSB)
```

**Extracting a plane** means keeping only bit `k` of every pixel and showing it as
`0` or `255`:

```text
b_k(x, y) = ( f(x, y) >> k ) & 1          bit value, 0 or 1
display   = 255 * b_k(x, y)               so humans can see it
```

- **Plane 7 (MSB)** looks like a rough, high-contrast version of the image.
- **Plane 0 (LSB)** looks like random noise — it carries the least visual information.

**Reconstructing** means rebuilding an image using only a chosen set of planes:

```text
f_hat(x, y) = Σ  b_k(x, y) · 2^k        for k in the selected planes
```

Example: reconstructing from planes `{7, 6, 5}` keeps the three most significant bits.
The image looks blocky/posterized but still recognizable. This is exactly the idea
behind image compression and **LSB watermarking/steganography** (hiding data in the
least significant plane, where the eye cannot see it).

### 3.3 Thresholding

**Goal:** turn a grayscale image into a binary image by separating foreground from
background.

**Global thresholding** uses one threshold `T` for the whole image:

```text
s = 255  if r > T
s = 0    otherwise
```

Choosing `T` by hand is fragile: a photo taken in dim light needs a different `T`
than the same scene in bright light. So we also implement **Otsu's method**, which
picks `T` automatically by maximizing the separation between the dark and bright
groups of pixels.

**Adaptive (local) thresholding** uses a *different* `T` for every pixel, computed
from a small window around it:

```text
T(x, y) = mean( window around (x, y) ) − C
s(x, y) = 255 if f(x, y) > T(x, y) else 0
```

where `C` is a small constant (e.g. `10`) that prevents flat regions from becoming
noise. This handles uneven lighting: a shadowed corner gets a lower threshold than a
bright corner, so text or objects stay detectable across the whole image.

> **Real-world uses:** document scanning / OCR, separating cells under a microscope,
> detecting defects on a production line, and creating masks for further processing.

---

## 4. The rules you must follow (from the README)

These are not optional; the GUI team depends on them.

1. **No GUI imports.** `src/algorithms/` must never import `customtkinter` or
   `matplotlib`.
2. **Standard signature.** First argument is a `numpy.uint8` image; return a
   `numpy.uint8` image with the **same shape** `(H, W)` or `(H, W, 3)`.
3. **No `uint8` arithmetic.** Convert to `float32` (or a wider integer type) before
   adding/subtracting/multiplying, then finish with
   `np.clip(result, 0, 255).astype(np.uint8)`.
4. **Support grayscale and RGB.** For intensity/threshold operations, work on
   **luminance**, not on the three colour channels independently (otherwise colours
   become distorted or speckled).
5. **No nested pixel loops.** Use NumPy vectorization so the GUI does not freeze.

---

## 5. Current state of the repository (audit)

Checked on branch `feat/task5-slicing`:

| File | State |
| :--- | :--- |
| `src/algorithms/slicing.py` | Complete: implements `intensity_slice`, `extract_bit_plane`, `reconstruct_from_planes`, `global_threshold`, `otsu_threshold`, and `adaptive_threshold`. |
| `tests/test_slicing.py` | Complete (local-only, gitignored): 80 unit tests covering all 6 functions. |
| `docs/math_formulas.md` | Updated with all Task 5 mathematical formulas and variable definitions. |

What was required versus the README:

- [x] Background-preserving mode for intensity slicing.
- [x] Bit-plane extraction (`plane 0…7`).
- [x] Reconstruction from selected bit planes.
- [x] Global thresholding (fixed `T`).
- [x] Otsu's automatic global threshold.
- [x] Adaptive (local mean) thresholding.
- [x] RGB handling for intensity slicing.
- [x] RGB handling for bit-plane slicing and thresholding.
- [x] Unit tests for intensity slicing (23 passing).
- [x] Unit tests for bit-plane slicing and thresholding (57 additional tests; 80 total passing).
- [x] Documentation of formulas and complete line-by-line beginner guide.

### Bug found in the old `intensity_slice` (fixed in Step 3)

The old code did this:

```python
selected = (image >= lower) & (image <= upper)
return np.where(selected, 255, 0).astype(np.uint8)
```

For a **grayscale** image this is correct. For an **RGB** image, `selected` has shape
`(H, W, 3)` — the test is applied to each colour channel separately. A pixel whose
red channel is in the band but whose blue channel is not became a random coloured
speckle instead of a clean white/black mask.

The fix: convert RGB to **luminance**, build a single 2D mask, then paint the masked
pixels white on a copy of the original. See Appendix B for the line-by-line version.

---

## 6. Roadmap (steady steps)

| Step | What we do | Status |
| :---: | :--- | :--- |
| 1 | Understand the task, set up the environment, write this guide | ✅ done |
| 2 | Learn the handful of NumPy ideas we need (masks, `np.where`, bitwise ops) | ✅ done |
| 3 | Implement intensity slicing (binary + background-preserving + RGB) | ✅ done |
| 4 | Implement bit-plane extraction and reconstruction | ✅ done |
| 5 | Implement global, Otsu, and adaptive thresholding | ✅ done |
| 6 | Write `pytest` tests for every function | ✅ done (80 tests) |
| 7 | Add formulas to `docs/math_formulas.md`, demo checklist, commit & PR | ✅ done |

---

## 7. How to run things (Windows PowerShell, from the project root)

```powershell
# activate the project environment
.\venv\Scripts\Activate.ps1

# run the test suite
pytest -v

# run only your tests
pytest tests/test_slicing.py -v
```

If PowerShell blocks the activation script, use the interpreter directly instead:

```powershell
.\venv\Scripts\python.exe -m pytest tests/test_slicing.py -v
```

---

## 8. Progress log

| Date | Step | Notes |
| :--- | :--- | :--- |
| 2026-11-21 | Step 1 | Audited repo, documented concepts, found RGB bug in `intensity_slice`, started dependency install. |
| 2026-11-21 | Step 2 | Installed all dependencies into `venv`; wrote the NumPy crash course (Appendix A). |
| 2026-11-21 | Step 3 | Rewrote `intensity_slice` with `binary` / `preserve` modes and luminance-based RGB handling; verified with a manual script. |
| 2026-11-22 | Step 6a | Added `pytest.ini`; wrote 23 unit tests for `intensity_slice`; all pass. |
| 2026-11-22 | Step 6b | Per request, `tests/test_slicing.py` and `pytest.ini` are now local-only (ignored by Git). |
| 2026-12-05 | Step 4 | Implemented `extract_bit_plane` and `reconstruct_from_planes` with `_is_int` / `_validate_plane`; committed `feat(slicing): add bit-plane extraction and reconstruction`. |
| 2026-12-05 | Step 5 | Implemented `global_threshold`, `otsu_threshold`, and `adaptive_threshold` (with O(H*W) integral image); committed `feat(slicing): add global, Otsu, and adaptive thresholding`. |
| 2026-12-05 | Step 6c | Added Otsu bimodal and adaptive uneven-lighting tests; all 80 tests in `tests/test_slicing.py` pass in 0.34s. |
| 2026-12-05 | Step 7 | Documented all Task 5 formulas in `docs/math_formulas.md` and added full code + line-by-line explanations (Appendices F–H) to `docs/task5_guide.md`. |

---

## 9. Appendix A — NumPy crash course

You do not need to learn all of Python. You need about ten NumPy ideas. Every snippet
below was actually run inside the project environment, so the outputs are real.

### 9.1 The Python syntax you will see

```python
def intensity_slice(image: np.ndarray, lower: int, mode: str = "binary") -> np.ndarray:
    """Docstring: explains what the function does."""
    # This is a comment.
    return image
```

| Piece | Meaning |
| :--- | :--- |
| `def name(...):` | Defines a function. The colon starts a block. |
| **Indentation** | Python uses spaces (4 per level) instead of `{ }`. Wrong indentation = error. |
| `image: np.ndarray` | *Type hint*: "this parameter should be a NumPy array". Documentation for humans; Python does not enforce it. |
| `mode: str = "binary"` | Default value: the caller may omit `mode`. |
| `-> np.ndarray` | Type hint for the return value. |
| `"""..."""` | Docstring: the function's built-in documentation. |
| `f"mode is {mode!r}"` | f-string: inserts variables into text. `!r` shows quotes around the value. |
| `raise ValueError("...")` | Stops execution and reports a clear error. |

### 9.2 Arrays, shape and dtype

```python
img = np.array([[10, 120, 200],
                [130, 140, 150]], dtype=np.uint8)

print(img.shape)   # (2, 3)  -> 2 rows, 3 columns
print(img.dtype)   # uint8
```

- `.shape` is `(height, width)` for grayscale and `(height, width, 3)` for RGB.
- `.dtype` is the number type. Ours is always `uint8` (0–255).

### 9.3 Comparisons create masks

```python
mask = (img >= 100) & (img <= 150)
```

```text
[[False  True False]
 [ True  True  True]]
```

- `img >= 100` produces a **boolean array** of the same shape.
- `&` means "and". **Always put parentheses around each comparison**, because `&`
  binds tighter than `>=` in Python.
- `|` means "or", `~` means "not".

### 9.4 `np.where`: choose between two values

```python
np.where(mask, 255, 0)
```

```text
[[  0 255   0]
 [255 255 255]]
```

Read it as: *"where `mask` is True use 255, otherwise use 0."* This is the classic
way to write a binary threshold/slice.

`np.where(mask, 255, img)` keeps the original value outside the mask:

```text
[[ 10 255 200]
 [255 255 255]]
```

### 9.5 Boolean mask assignment (the trick our function uses)

```python
result = img.copy()
result[mask] = 255
```

This selects **only the pixels where the mask is True** and writes 255 into them.
For an RGB image, a 2D mask of shape `(H, W)` selects whole pixels, so all three
colour channels are set together — no coloured speckles.

### 9.6 Why `uint8` math is dangerous

```python
a = np.array([250], dtype=np.uint8)
b = np.array([10],  dtype=np.uint8)

print(a + b)                                  # [4]      <-- overflow!
print(a.astype(np.float32) + b.astype(np.float32))  # [260.]  <-- correct
```

`250 + 10 = 260`, which does not fit in 0–255, so it wraps around to `4`.
**Always convert to `float32` before arithmetic**, then bring the result back:

```python
np.clip(result, 0, 255).astype(np.uint8)
```

`np.clip` squashes values into `[0, 255]`; `.astype(np.uint8)` converts the type.

### 9.7 Bit operations

```python
val = 156                       # 10011100 in binary
bit7 = (val >> 7) & 1           # shift right 7, keep last bit -> 1
```

| Operator | Meaning |
| :--- | :--- |
| `>> k` | Shift bits right by `k` (drops the `k` lowest bits). |
| `& 1` | Keep only the last bit (0 or 1). |
| `<< k` | Shift bits left by `k` (multiply by `2^k`). |
| `\|` | Bitwise OR; used to combine planes. |

Verified example for `156`:

```text
plane 7: bit=1 display=255
plane 6: bit=0 display=0
plane 0: bit=0 display=0
```

Reconstructing from planes 7, 6 and 5 gives `128` (`10000000`), because 156 has a 1
only in bit 7 among those three.

### 9.8 Luminance and the `...` syntax

```python
rgb = np.array([[[255, 0, 0], [0, 255, 0], [0, 0, 255]]], dtype=np.uint8)

lum = 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]
```

```text
[[ 76.245 149.685  29.07 ]]
```

- `rgb[..., 0]` means "all rows, all columns, channel 0". The `...` (Ellipsis) is a
  shorthand for "every dimension before this one".
- The three weights are the standard **ITU-R BT.601** luma weights. Green contributes
  the most because human eyes are most sensitive to green.
- Pure green is the brightest (`149.685`), pure blue the darkest (`29.07`).

### 9.9 Turning a 2D result back into 3 channels

```python
gray = np.array([[0, 255]], dtype=np.uint8)
np.stack([gray] * 3, axis=-1).shape   # (1, 2, 3)
```

`[gray] * 3` makes a list of three identical 2D arrays; `np.stack(..., axis=-1)`
glues them along a new last axis. We need this when a function must return the same
shape as an RGB input.

---

## 10. Appendix B — Helpers & `intensity_slice` explained line by line

These are the shared helper functions and `intensity_slice` from `src/algorithms/slicing.py`. Open `src/algorithms/slicing.py` next to this section (and see Appendices F–H below for the rest of the file).

### 10.1 The helpers

```python
_LUMA_R, _LUMA_G, _LUMA_B = 0.299, 0.587, 0.114
_VALID_MODES = ("binary", "preserve")
```

Constants (uppercase by convention). The leading underscore means "private to this module".

```python
def _is_int(value) -> bool:
    """Return True for integers while rejecting booleans (bool subclasses int)."""
    return isinstance(value, (int, np.integer)) and not isinstance(value, (bool, np.bool_))


def _is_number(value) -> bool:
    """Return True for real numbers while rejecting booleans."""
    return isinstance(value, (int, float, np.integer, np.floating)) and not isinstance(
        value, (bool, np.bool_)
    )
```

- **Why reject booleans?** In Python, `bool` is a subclass of `int` (`isinstance(True, int)` is `True`, and `True == 1`!). Without `not isinstance(value, (bool, np.bool_))`, passing `True` as a bit plane or threshold would silently behave like `1` instead of raising an error.
- `_is_int` accepts both standard Python `int` and NumPy integer scalars (`np.int64`, etc.).
- `_is_number` accepts integers and floats (used for the `c` parameter in `adaptive_threshold`).

```python
def _validate_plane(plane: int) -> int:
    if not _is_int(plane):
        raise TypeError("plane must be an integer")
    if not 0 <= plane <= 7:
        raise ValueError("plane must be between 0 and 7")
    return int(plane)


def _mask_to_binary(mask: np.ndarray, shape: tuple[int, ...]) -> np.ndarray:
    """Convert a 2D boolean mask into a 0/255 uint8 image of `shape`."""
    result = np.zeros(shape, dtype=np.uint8)
    result[mask] = 255
    return result
```

- `_validate_plane` enforces that any bit-plane index is a real integer from `0` to `7` and converts NumPy integers to plain Python `int`.
- `_mask_to_binary` builds an all-black (`0`) `uint8` array of the target `shape` and sets every pixel where `mask` is `True` to `255` (for RGB shapes `(H, W, 3)`, a 2D `(H, W)` mask sets all 3 channels of each selected pixel to `255` at once!).

```python
def _validate_image(image: np.ndarray) -> None:
    if not isinstance(image, np.ndarray):
        raise TypeError("image must be a NumPy array")
    if image.dtype != np.uint8:
        raise ValueError("image must have dtype uint8")
    if image.ndim == 2:
        return
    if image.ndim == 3 and image.shape[2] == 3:
        return
    raise ValueError("image must have shape (H, W) or (H, W, 3)")
```

- `isinstance(image, np.ndarray)` asks "is this object a NumPy array?".
- `image.ndim` is the number of dimensions: `2` = grayscale, `3` = colour.
- `image.shape[2]` is the channel count for a 3D array.
- Validation happens **before** any maths, so errors are clear instead of mysterious.

```python
def _to_luminance(image: np.ndarray) -> np.ndarray:
    if image.ndim == 2:
        return image.astype(np.float32)

    rgb = image.astype(np.float32)
    return _LUMA_R * rgb[..., 0] + _LUMA_G * rgb[..., 1] + _LUMA_B * rgb[..., 2]
```

- Grayscale: just convert `uint8` → `float32` (safe for later maths).
- RGB: collapse three channels into one brightness value per pixel.
- `astype(np.float32)` is essential: multiplying `uint8` by `0.299` would also work, but converting first makes the intent explicit and avoids surprises.

### 10.2 The `intensity_slice` function

```python
def intensity_slice(
    image: np.ndarray,
    lower: int,
    upper: int,
    mode: str = "binary",
) -> np.ndarray:
```

Four parameters: the image, the band bounds, and the presentation mode. `mode` has a default so calls with three arguments still work.

```python
    _validate_image(image)
    if not _is_int(lower):
        raise TypeError("lower must be an integer")
    if not _is_int(upper):
        raise TypeError("upper must be an integer")
    if not 0 <= lower <= upper <= 255:
        raise ValueError("bounds must satisfy 0 <= lower <= upper <= 255")
    if mode not in _VALID_MODES:
        raise ValueError(f"mode must be one of {_VALID_MODES}, got {mode!r}")
```

- `_is_int(...)` accepts both plain Python integers and NumPy integers while rejecting booleans.
- `0 <= lower <= upper <= 255` is a chained comparison: all conditions at once.
- Checking `mode` early prevents a silent wrong result later.

```python
    luminance = _to_luminance(image)
    mask = (luminance >= lower) & (luminance <= upper)
```

One mask for the whole image, computed from brightness. This is the fix for the old
RGB bug: the mask is 2D, not one mask per colour channel.

```python
    result = np.zeros_like(image) if mode == "binary" else image.copy()
```

- `np.zeros_like(image)` makes an all-black image with the same shape and dtype.
- `image.copy()` is important: without `.copy()`, `result` would be the *same object*
  as the caller's image, and we would silently modify the original. The pipeline needs
  the original untouched for Undo/Redo.

```python
    result[mask] = 255
    return result
```

- Selects the masked pixels and paints them white.
- Works identically for grayscale and RGB.
- Returns `uint8` because both `zeros_like` and `copy` preserve the input dtype.

### 10.3 Behaviour table

For `intensity_slice(img, 100, 150)`:

| Input pixel | `binary` | `preserve` |
| :---: | :---: | :---: |
| 50 | 0 | 50 |
| 100 | 255 | 255 |
| 150 | 255 | 255 |
| 200 | 0 | 200 |

For a pure-red RGB pixel `(255, 0, 0)` (luminance `76.2`) with band `[70, 80]`:

| Mode | Output |
| :--- | :--- |
| `binary` | `(255, 255, 255)` — white pixel |
| `preserve` | `(255, 255, 255)` — white pixel |

And a grey pixel `(128, 128, 128)` outside the band stays `(128, 128, 128)` in
`preserve` mode. This is exactly what the verification script printed.

### 10.4 How the GUI will call it

```python
from src.algorithms.slicing import intensity_slice

processed = intensity_slice(image, lower=100, upper=150, mode="preserve")
```

That is the whole integration surface for the control-panel developer: three sliders /
options, one function call, same-shape image back.

---

## 11. Appendix C — Manual verification script

We checked the function with a small throwaway script (not committed) that printed:

```text
== grayscale, binary, band [100,150] ==
[[  0 255 255]
 [255   0   0]]
== grayscale, preserve, band [100,150] ==
[[ 50 255 255]
 [255 200   0]]
== RGB preserve, band [70,80] ==
input : [[[255, 0, 0], [0, 0, 0], [128, 128, 128]]]
output: [[[255, 255, 255], [0, 0, 0], [128, 128, 128]]]
shape: (1, 3, 3) dtype: uint8
OK
```

The formal `pytest` version of these checks arrives in Step 6.

---

## 12. Appendix D — FAQ: what is the "luminance test" and why add it?

There is no separate test called "the luminance test". It is the **same band test**
(`lower <= value <= upper`), but applied to **one brightness number per pixel**
instead of three colour numbers. The line is:

```python
luminance = _to_luminance(image)
mask = (luminance >= lower) & (luminance <= upper)
```

### Reason 1 — Slicing is defined on a gray level

Intensity slicing comes from grayscale image processing: "select pixels whose
brightness is between A and B". A colour pixel has three values, so "brightness"
must first be reduced to a single number. Luminance is that number.

### Reason 2 — A pixel is one object, not three independent pixels

The old code tested each channel separately. A pixel could pass the test in blue but
fail in red and green, producing a coloured speckle. Real example, pixel
`(R=200, G=50, B=100)`, band `[90, 110]`:

| Version | Output | Explanation |
| :--- | :--- | :--- |
| Old (per channel) | `(0, 0, 255)` — blue speckle | Only `B=100` is inside the band |
| New (luminance) | `(255, 255, 255)` — white | Luminance is `100.55`, inside the band |

The pixel is one colour; it should get one decision, not three.

### Reason 3 — Human vision is not equal across channels

A naive average `(R + G + B) / 3` would say pure red, green and blue are equally
bright. They are not:

| Colour | RGB | Simple average | Luminance (BT.601) |
| :--- | :--- | :---: | :---: |
| Red | `(255, 0, 0)` | 85.0 | **76.2** |
| Green | `(0, 255, 0)` | 85.0 | **149.7** |
| Blue | `(0, 0, 255)` | 85.0 | **29.1** |

We perceive green as much brighter than blue. The weights
`0.299 R + 0.587 G + 0.114 B` encode that: green ≈ 59 %, red ≈ 30 %, blue ≈ 11 %.
This is the standard **ITU-R BT.601** luma formula, the same one OpenCV uses for
`COLOR_BGR2GRAY`.

### Reason 4 — The README requires it

Rule 4 says intensity transforms must work on the **luminance** channel, not on RGB
channels independently, "to avoid hue distortion". Doing the same in slicing keeps
all modules consistent and makes the GUI results predictable.

### One subtlety: channel order

`src/core/image_io.py` converts images from OpenCV's **BGR** to **RGB** on load. So
channel 0 is Red. We therefore apply the weights manually in RGB order. Calling
`cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)` on an RGB array would swap the red and blue
weights and give wrong brightness for strongly coloured images.

### When luminance is *not* used

Bit-plane slicing works on the raw 8-bit value of each channel, so it does not need a
luminance conversion. Thresholding, like intensity slicing, does use luminance.

---

## 13. Appendix E — How to test code like this

### 13.1 Why tests are worth the time

- **They catch bugs before the GUI does.** A wrong pixel value is easy to spot in a
  4×5 test image; it is almost impossible to spot in a 4K photo.
- **They prove the contract.** Every test checks shape, dtype and value range, so the
  GUI developer can trust your module.
- **They make refactoring safe.** Change the implementation, run the tests, and you
  know immediately if you broke something.
- **They are presentation evidence.** "23 automated tests pass" is a strong slide.

Manual testing (printing a tiny array in the Python prompt) is fine while exploring.
`pytest` is how you keep that check forever and re-run it after every change.

### 13.2 The universal pattern: Arrange → Act → Assert

```python
def test_bounds_are_inclusive():
    # Arrange: a tiny image where we know the right answer
    image = np.array([[99, 100, 150, 151]], dtype=np.uint8)

    # Act: call the function exactly once
    result = intensity_slice(image, 100, 150)

    # Assert: compare against the expected answer
    expected = np.array([[0, 255, 255, 0]], dtype=np.uint8)
    np.testing.assert_array_equal(result, expected)
```

One behaviour per test. If it fails, the test name tells you what broke.

### 13.3 How pytest finds tests

pytest automatically discovers:

- files named `test_*.py` or `*_test.py`
- functions named `test_*`
- classes named `Test*`

You do **not** need a `main()` function or a test runner class. Just write functions.

### 13.4 The five tools used in `tests/test_slicing.py`

#### Plain `assert`

```python
assert result.shape == image.shape
assert result.dtype == np.uint8
```

If the condition is False, pytest reports the line and stops that test.

#### `np.testing.assert_array_equal` for arrays

```python
np.testing.assert_array_equal(result, expected)
```

Do **not** write `assert result == expected` for NumPy arrays. `==` returns an array
of booleans, and Python cannot decide whether that whole array is "true". The NumPy
helper compares every element and prints a readable diff when they differ.

#### `pytest.raises` for expected errors

```python
with pytest.raises(ValueError):
    intensity_slice(np.zeros((2, 2), dtype=np.float32), 0, 255)
```

This test **passes only if** the function raises `ValueError`. It proves your
validation works, and it prevents a silent wrong answer from reaching the GUI.

#### `@pytest.mark.parametrize` to avoid copy-paste

```python
@pytest.mark.parametrize("mode", ["binary", "preserve"])
def test_input_is_not_mutated(mode):
    ...
```

pytest runs the same test once per value. One test body, many cases, and each case is
reported separately.

#### Seeded randomness for reproducibility

```python
rng = np.random.default_rng(seed=0)
image = rng.integers(0, 256, size=shape, dtype=np.uint8)
```

A fixed seed means the "random" image is identical on every run. Without it, a
failure could be impossible to reproduce.

#### Bonus syntax: `*BAND` unpacking

```python
BAND = (100, 150)
intensity_slice(GRAY, *BAND)      # same as intensity_slice(GRAY, 100, 150)
```

The `*` unpacks a tuple into separate positional arguments. It keeps the test short
and guarantees that every test uses the same band.

### 13.5 What we test (and why)

| Test group | Question it answers |
| :--- | :--- |
| Binary / preserve correctness | Does the band logic produce the right values? |
| Inclusive bounds | Are `lower` and `upper` themselves selected? |
| Default mode | Does omitting `mode` behave like `binary`? |
| Shape and dtype | Does the output satisfy the project contract? |
| RGB luminance | Is the decision based on brightness, not one channel? |
| No colour speckles | Can a pixel be half-white? (It must not.) |
| Preserve colours | Are outside pixels left exactly unchanged? |
| No mutation | Is the caller's original image still intact for Undo/Redo? |
| Validation errors | Do bad inputs fail loudly instead of silently? |

Notice that we test **behaviour**, not implementation. We never assert "the function
called `_to_luminance`". If you rewrite the internals tomorrow, these tests should
still pass as long as the behaviour is correct.

### 13.6 Running the tests

From the project root:

```powershell
# run everything
.\venv\Scripts\pytest.exe -q

# run only your file, with one line per test
.\venv\Scripts\pytest.exe tests\test_slicing.py -v

# run only tests whose name contains "rgb"
.\venv\Scripts\pytest.exe -k rgb -v

# run one specific test
.\venv\Scripts\pytest.exe tests\test_slicing.py::test_bounds_are_inclusive -v

# stop at the first failure
.\venv\Scripts\pytest.exe -x
```

| Flag | Meaning |
| :--- | :--- |
| `-q` | Quiet: dots instead of full names. |
| `-v` | Verbose: one line per test. |
| `-k TEXT` | Only tests whose name matches `TEXT`. |
| `-x` | Stop after the first failure. |
| `--lf` | Re-run only the tests that failed last time. |

### 13.7 Reading a failure

A failure looks like this:

```text
FAILED tests/test_slicing.py::test_bounds_are_inclusive - AssertionError
E   AssertionError:
E   Arrays are not equal
E   Mismatched elements: 1 / 4 (25%)
E   x: array([[  0, 255, 255, 255]], dtype=uint8)
E   y: array([[  0, 255, 255,   0]], dtype=uint8)
```

Read it bottom-up:

1. `x` is what your function returned.
2. `y` is what you expected.
3. The mismatch is the last element: `151` was incorrectly selected.
4. That points straight at the comparison operator (`<=` versus `<`).

This is why tests use **tiny, hand-checkable** images. Debugging a 4-element array is
easy; debugging a photo is not.

### 13.8 Why `pytest.ini` was added

Running plain `pytest` initially failed with:

```text
ModuleNotFoundError: No module named 'src'
```

Python only searches certain folders for imports. The `pytest.ini` file tells pytest
to add the project root to that search path:

```ini
[pytest]
pythonpath = .
testpaths = tests
```

Now both `pytest` and `python -m pytest` work from the project root.

### 13.9 Current result

```text
$ .\venv\Scripts\pytest.exe tests/test_slicing.py -q
................................................................................ [100%]
80 passed in 0.34s
```

> **Repository note:** `tests/test_slicing.py` and `pytest.ini` are listed in
> `.gitignore`, so they exist only on the author's machine. The commands above still
> work locally, but the shared repository contains the algorithm and this guide, not
> the test suite. The environment (`venv/`) and caches (`__pycache__/`,
> `.pytest_cache/`) were already ignored.

### 13.10 Common beginner mistakes

| Mistake | Fix |
| :--- | :--- |
| `assert result == expected` on arrays | Use `np.testing.assert_array_equal`. |
| Testing only the happy path | Add boundary cases and invalid-input cases. |
| One giant test with 20 assertions | One behaviour per test, so failures are localised. |
| Random input without a seed | Use `np.random.default_rng(seed=0)`. |
| Comparing floats with `==` | Use `np.isclose` / `pytest.approx`. |
| Testing private helpers instead of behaviour | Test the public function's output. |
| A test that cannot fail (`assert True`) | Assert something specific. |
| Forgetting mutation checks | Compare a `.copy()` taken before the call. |

### 13.11 Complete test coverage

All three deliverables in `src/algorithms/slicing.py` now have automated tests in `tests/test_slicing.py` (80 tests total):

- **Intensity slicing (23 tests):** binary/preserve modes, inclusive bounds, RGB luminance (no speckles), no input mutation, input validation.
- **Bit-plane slicing (38 tests):** extracting planes `0…7` on grayscale & RGB, reconstructing from selected planes, reconstructing from all 8 planes equals the original image, empty/duplicate/unordered plane lists, validation (including rejecting `True`, bare ints, and strings).
- **Thresholding (19 tests):** global thresholding (exclusive boundary `>`, `0`, `255`, RGB), Otsu thresholding (bimodal separation, uniform image, RGB), adaptive thresholding (uneven lighting, RGB), and parameter validation (`block_size` odd `>= 3`, finite `c`).

---

## 14. Appendix F — Bit-plane slicing explained line by line

### 14.1 `extract_bit_plane`

```python
def extract_bit_plane(image: np.ndarray, plane: int) -> np.ndarray:
    _validate_image(image)
    plane = _validate_plane(plane)
    return (((image >> plane) & 1) * 255).astype(np.uint8)
```

Let's walk through what happens to pixel value `156` (`10011100` in binary) when `plane = 4`:

1. `_validate_image(image)` ensures we received a valid `uint8` 2D or 3D RGB NumPy array.
2. `plane = _validate_plane(plane)` verifies `plane` is an integer in `0…7` (and not a boolean like `True`).
3. `image >> plane` shifts every pixel's bits right by `4` places:
   - `10011100 >> 4` becomes `00001001` (the bit that used to be at position 4 is now at the very right end, position 0).
4. `& 1` masks out every bit except position 0:
   - `00001001 & 00000001` becomes `1` (if bit 4 was `1`) or `0` (if bit 4 was `0`).
5. `* 255` scales `0 / 1` up to `0 / 255` so the bit plane is visible on screen (otherwise `1` looks pure black to human eyes!).
6. `.astype(np.uint8)` ensures the return type matches the project contract (`uint8`), and because `>>` and `&` never mutate `image`, the original array is safe for Undo/Redo.

> **Why no luminance conversion here?** Bit-plane slicing inspects the raw stored bits of every number in the array. For an RGB pixel `(R, G, B)`, extracting plane `k` shows bit `k` of Red, bit `k` of Green, and bit `k` of Blue independently.

### 14.2 `reconstruct_from_planes`

```python
def reconstruct_from_planes(image: np.ndarray, planes: Iterable[int]) -> np.ndarray:
    _validate_image(image)
    if isinstance(planes, (str, bytes)):
        raise TypeError("planes must be an iterable of integers")

    bitmask = 0
    for plane in planes:
        bitmask |= 1 << _validate_plane(plane)

    return (image & np.uint8(bitmask)).astype(np.uint8)
```

Why is this so short? Instead of extracting each plane one by one and adding them up in a slow loop over images, we build **one single 8-bit mask** first:

1. `if isinstance(planes, (str, bytes)):` — In Python, a string like `"7"` is iterable (iterating over `"7"` yields `"7"`). Rejecting `str` and `bytes` upfront gives a clean `TypeError`. If someone passes a bare integer like `7` or `None`, the `for plane in planes:` loop automatically raises `TypeError: '...' object is not iterable`.
2. `bitmask = 0` starts with `00000000` in binary.
3. For each `plane` in `planes`:
   - `_validate_plane(plane)` confirms `0 <= plane <= 7`.
   - `1 << plane` creates a number with **only bit `plane` turned on** (e.g., `1 << 7 = 128 = 10000000`, `1 << 2 = 4 = 00000100`).
   - `bitmask |= ...` uses bitwise OR (`|`) to turn that bit on inside `bitmask`. Because `|` is idempotent (`1 | 1 == 1`) and commutative, **duplicates and ordering don't matter** (`[5, 7, 6, 7]` produces the exact same `bitmask` as `[7, 6, 5]`).
   - If `planes` is empty `[]`, `bitmask` stays `0`, so the result is all black (`0`).
4. `image & np.uint8(bitmask)` applies bitwise AND across the entire NumPy array in one C-speed operation! Only the bits enabled in `bitmask` survive; all other bits are zeroed out.

Concrete trace for pixel `156` (`10011100`) and `planes = [7, 6, 5]`:

```text
1 << 7 = 10000000 (128)
1 << 6 = 01000000 (64)
1 << 5 = 00100000 (32)
bitmask = 10000000 | 01000000 | 00100000 = 11100000 (224)

pixel:   10011100 (156)
bitmask: 11100000 (224)
AND  ->  10000000 (128)
```

### 14.3 How the GUI calls bit-plane slicing

```python
from src.algorithms.slicing import extract_bit_plane, reconstruct_from_planes

msb_view = extract_bit_plane(image, plane=7)
compressed = reconstruct_from_planes(image, planes=[7, 6, 5])
```

---

## 15. Appendix G — Thresholding explained line by line

### 15.1 `global_threshold`

```python
def global_threshold(image: np.ndarray, threshold: int) -> np.ndarray:
    _validate_image(image)
    if not _is_int(threshold):
        raise TypeError("threshold must be an integer")
    if not 0 <= threshold <= 255:
        raise ValueError("threshold must be between 0 and 255")

    return _mask_to_binary(_to_luminance(image) > threshold, image.shape)
```

- `_to_luminance(image)` gives a 2D `(H, W)` `float32` brightness map (works identically for grayscale and RGB).
- `_to_luminance(image) > threshold` creates a 2D boolean mask: `True` where brightness is **strictly greater** than `threshold`, `False` otherwise.
- `_mask_to_binary(..., image.shape)` creates a `uint8` array of the original shape filled with `0`, and paints `255` wherever the mask is `True`.
- Notice what happens at the extremes:
  - `threshold = 0`: pixel `0` is not `> 0` (`0`), while `1…255` become `255`.
  - `threshold = 255`: no 8-bit pixel is `> 255`, so the whole image becomes `0`.

### 15.2 `otsu_threshold` (automatic threshold selection)

```python
def otsu_threshold(image: np.ndarray) -> np.ndarray:
    _validate_image(image)
    gray = np.rint(_to_luminance(image)).astype(np.uint8)
    hist = np.bincount(gray.ravel(), minlength=256).astype(np.float64)
    probs = hist / hist.sum()

    w0 = np.cumsum(probs)
    w1 = 1.0 - w0
    cum_mean = np.cumsum(np.arange(256, dtype=np.float64) * probs)
    total_mean = cum_mean[-1]

    denom = w0 * w1
    between_var = np.divide(
        (total_mean * w0 - cum_mean) ** 2,
        denom,
        out=np.zeros_like(denom),
        where=denom > 0,
    )
    return global_threshold(image, int(np.argmax(between_var)))
```

How does Otsu pick the best threshold without testing 256 images in a loop?

1. `gray = np.rint(_to_luminance(image)).astype(np.uint8)` rounds luminance values to nearest integers `0…255` so we can count them in a 256-bin histogram.
2. `gray.ravel()` flattens the 2D image into a 1D list of pixels, and `np.bincount(..., minlength=256)` counts how many pixels have each brightness `0, 1, …, 255` in one fast pass.
3. `probs = hist / hist.sum()` turns counts into probabilities (fractions summing to `1.0`).
4. For every possible threshold `t` from `0` to `255` **simultaneously**:
   - `w0 = np.cumsum(probs)` is the fraction of pixels with intensity `<= t` (the dark class).
   - `w1 = 1.0 - w0` is the fraction of pixels with intensity `> t` (the bright class).
   - `cum_mean = np.cumsum(np.arange(256, dtype=np.float64) * probs)` is the cumulative intensity sum up to `t`; `total_mean = cum_mean[-1]` is the overall average brightness of the whole image.
5. `between_var` measures how far apart the dark class mean and bright class mean are for each candidate `t`.
   - `np.divide(..., out=np.zeros_like(denom), where=denom > 0)` safely skips any `t` where `w0` or `w1` is `0` (such as uniform images) instead of dividing by zero and printing a `RuntimeWarning`.
6. `np.argmax(between_var)` returns the index `t` (`0…255`) with the highest separation score, and we pass that `t` straight to `global_threshold(image, ...)`.

### 15.3 `adaptive_threshold` (uneven lighting)

```python
def adaptive_threshold(
    image: np.ndarray,
    block_size: int = 11,
    c: float = 2.0,
) -> np.ndarray:
    _validate_image(image)
    if not _is_int(block_size):
        raise TypeError("block_size must be an integer")
    if block_size < 3 or block_size % 2 == 0:
        raise ValueError("block_size must be an odd integer >= 3")
    if not _is_number(c):
        raise TypeError("c must be a real number")
    if not np.isfinite(c):
        raise ValueError("c must be finite")

    lum = _to_luminance(image)
    pad = block_size // 2
    padded = np.pad(lum.astype(np.float64), pad, mode="edge")
    # 2D summed-area table (integral image) computes any window sum in O(1) per pixel.
    sat = np.pad(padded, ((1, 0), (1, 0))).cumsum(axis=0).cumsum(axis=1)
    local_mean = (
        sat[block_size:, block_size:]
        - sat[:-block_size, block_size:]
        - sat[block_size:, :-block_size]
        + sat[:-block_size, :-block_size]
    ) / (block_size * block_size)

    return _mask_to_binary(lum > (local_mean - float(c)), image.shape)
```

Let's unpack every detail:

1. **Why must `block_size` be an odd integer `>= 3`?**
   An odd window (`3×3`, `5×5`, `11×11`, …) has a single pixel at its exact center, with `pad = block_size // 2` neighbors on every side. `block_size = 1` would just compare a pixel to itself.
2. **Why `mode="edge"` padding?**
   Border pixels still need a full `block_size × block_size` window. `mode="edge"` repeats the nearest border pixel outward instead of padding with `0` (zero padding would artificially darken the edges of bright photos and create false white borders). It also works cleanly even when `block_size` is larger than a tiny test image (e.g., a `2×3` array with `block_size=5`).
3. **How does the 2D integral image (`sat`) work?**
   Suppose you want the sum of numbers inside rectangle `D` below. Every entry `sat[r, c]` stores the sum of everything above and to the left of `(r, c)`:

   ```text
   +---------+-------+
   |    A    |   B   |
   +---------+-------+
   |    C    |   D   |
   +---------+-------+

   sum(D) = sat[bottom_right] - sat[top_right] - sat[bottom_left] + sat[top_left]
   ```

   We subtract `A + B` and `A + C`, which removes `A` twice, so we add `A` back once!
   - `np.pad(padded, ((1, 0), (1, 0)))` adds one row and column of `0`s at the top/left so top-edge lookups are valid without special `if` branches.
   - `.cumsum(axis=0).cumsum(axis=1)` builds the entire table in two fast NumPy passes.
   - Using `float64` prevents floating-point rounding drift when summing millions of pixels on 4K images.
   - Because of this trick, `adaptive_threshold` takes the **exact same time** whether `block_size` is `3` or `101`!
4. **What does `c` do?**
   We compare `lum > (local_mean - c)`. A small positive `c` (like `2.0` or `5.0`) sets the threshold slightly below the local average, so flat paper regions (`lum == local_mean > local_mean - c`) become white (`255`) while dark ink/objects become black (`0`), regardless of shadows across the page.

### 15.4 How the GUI calls thresholding

```python
from src.algorithms.slicing import (
    adaptive_threshold,
    global_threshold,
    otsu_threshold,
)

bw_global = global_threshold(image, threshold=128)
bw_otsu = otsu_threshold(image)
bw_adapt = adaptive_threshold(image, block_size=11, c=2.0)
```

---

## 16. Appendix H — Complete `src/algorithms/slicing.py` source & Demo checklist

### 16.1 Complete module source code

```python
# Task 5: Intensity slicing, bit-plane slicing, and thresholding algorithms.
from collections.abc import Iterable
import numpy as np

# Constants for converting RGB to luminance.
# Pulled from https://en.wikipedia.org/wiki/Grayscale#Converting_color_to_grayscale

_LUMA_R, _LUMA_G, _LUMA_B = 0.299, 0.587, 0.114
# Because we have two main modes, binary and background-preserving.
_VALID_MODES = ("binary", "preserve")


def _is_int(value) -> bool:
    """Return True for integers while rejecting booleans (bool subclasses int)."""
    return isinstance(value, (int, np.integer)) and not isinstance(value, (bool, np.bool_))


def _is_number(value) -> bool:
    """Return True for real numbers while rejecting booleans."""
    return isinstance(value, (int, float, np.integer, np.floating)) and not isinstance(
        value, (bool, np.bool_)
    )


def _validate_plane(plane: int) -> int:
    if not _is_int(plane):
        raise TypeError("plane must be an integer")
    if not 0 <= plane <= 7:
        raise ValueError("plane must be between 0 and 7")
    return int(plane)


def _mask_to_binary(mask: np.ndarray, shape: tuple[int, ...]) -> np.ndarray:
    """Convert a 2D boolean mask into a 0/255 uint8 image of `shape`."""
    result = np.zeros(shape, dtype=np.uint8)
    result[mask] = 255
    return result


# Function for clear exception handling of the incoming array, instead of repeating the same code.
def _validate_image(image: np.ndarray) -> None:
    if not isinstance(image, np.ndarray):
        raise TypeError("image must be a NumPy array")
    if image.dtype != np.uint8:
        raise ValueError("image must have dtype uint8")
    if image.ndim == 2:
        return
    if image.ndim == 3 and image.shape[2] == 3:
        return
    raise ValueError("image must have shape (H, W) or (H, W, 3)")


# Because we want to support both grayscale and RGB images, we need to convert RGB to luminance for the slicing operation.
def _to_luminance(image: np.ndarray) -> np.ndarray:
    if image.ndim == 2:
        return image.astype(np.float32)

    rgb = image.astype(np.float32)
    return _LUMA_R * rgb[..., 0] + _LUMA_G * rgb[..., 1] + _LUMA_B * rgb[..., 2]


# Start of the main function for intensity slicing.
def intensity_slice(
    image: np.ndarray,
    lower: int,
    upper: int,
    mode: str = "binary",
) -> np.ndarray:
    """Highlight pixels whose luminance falls inside [lower, upper].

    Args:
        image: Input image of shape (H, W) or (H, W, 3), dtype uint8.
        lower: Inclusive lower intensity bound (0..255).
        upper: Inclusive upper intensity bound (lower..255).
        mode: 'binary' (0/255) or 'preserve' (keep outside pixels).
    Returns:
        Processed image with the same shape and dtype uint8.
    """
    _validate_image(image)
    if not _is_int(lower):
        raise TypeError("lower must be an integer")
    if not _is_int(upper):
        raise TypeError("upper must be an integer")
    if not 0 <= lower <= upper <= 255:
        raise ValueError("bounds must satisfy 0 <= lower <= upper <= 255")
    if mode not in _VALID_MODES:
        raise ValueError(f"mode must be one of {_VALID_MODES}, got {mode!r}")

    luminance = _to_luminance(image)
    mask = (luminance >= lower) & (luminance <= upper)

    # Binary mode starts from black, preserve mode starts from the original.
    result = np.zeros_like(image) if mode == "binary" else image.copy()

    # Every selected pixel becomes white (all channels, for RGB).
    result[mask] = 255
    return result


def extract_bit_plane(image: np.ndarray, plane: int) -> np.ndarray:
    """Extract a single bit plane (0=LSB .. 7=MSB) scaled to 0 or 255.

    Args:
        image: Input image of shape (H, W) or (H, W, 3), dtype uint8.
        plane: Bit position in 0..7.
    Returns:
        Binary uint8 image (values 0 and 255) with the same shape.
    """
    _validate_image(image)
    plane = _validate_plane(plane)
    return (((image >> plane) & 1) * 255).astype(np.uint8)


def reconstruct_from_planes(image: np.ndarray, planes: Iterable[int]) -> np.ndarray:
    """Reconstruct an image keeping only the selected bit planes (0..7).

    Args:
        image: Input image of shape (H, W) or (H, W, 3), dtype uint8.
        planes: Iterable of bit plane indices in 0..7.
    Returns:
        Reconstructed uint8 image with the same shape.
    """
    _validate_image(image)
    if isinstance(planes, (str, bytes)):
        raise TypeError("planes must be an iterable of integers")

    bitmask = 0
    for plane in planes:
        bitmask |= 1 << _validate_plane(plane)

    return (image & np.uint8(bitmask)).astype(np.uint8)


def global_threshold(image: np.ndarray, threshold: int) -> np.ndarray:
    """Binarize an image using a fixed luminance threshold (s = 255 if r > T else 0).

    Args:
        image: Input image of shape (H, W) or (H, W, 3), dtype uint8.
        threshold: Cutoff intensity in 0..255 (strictly greater passes).
    Returns:
        Binary uint8 image (values 0 and 255) with the same shape.
    """
    _validate_image(image)
    if not _is_int(threshold):
        raise TypeError("threshold must be an integer")
    if not 0 <= threshold <= 255:
        raise ValueError("threshold must be between 0 and 255")

    return _mask_to_binary(_to_luminance(image) > threshold, image.shape)


def otsu_threshold(image: np.ndarray) -> np.ndarray:
    """Automatically binarize an image using Otsu's between-class variance method.

    Args:
        image: Input image of shape (H, W) or (H, W, 3), dtype uint8.
    Returns:
        Binary uint8 image (values 0 and 255) with the same shape.
    """
    _validate_image(image)
    gray = np.rint(_to_luminance(image)).astype(np.uint8)
    hist = np.bincount(gray.ravel(), minlength=256).astype(np.float64)
    probs = hist / hist.sum()

    w0 = np.cumsum(probs)
    w1 = 1.0 - w0
    cum_mean = np.cumsum(np.arange(256, dtype=np.float64) * probs)
    total_mean = cum_mean[-1]

    denom = w0 * w1
    between_var = np.divide(
        (total_mean * w0 - cum_mean) ** 2,
        denom,
        out=np.zeros_like(denom),
        where=denom > 0,
    )
    return global_threshold(image, int(np.argmax(between_var)))


def adaptive_threshold(
    image: np.ndarray,
    block_size: int = 11,
    c: float = 2.0,
) -> np.ndarray:
    """Binarize an image using the local neighborhood mean minus constant `c`.

    Args:
        image: Input image of shape (H, W) or (H, W, 3), dtype uint8.
        block_size: Odd window size >= 3 around each pixel.
        c: Constant subtracted from the local mean threshold.
    Returns:
        Binary uint8 image (values 0 and 255) with the same shape.
    """
    _validate_image(image)
    if not _is_int(block_size):
        raise TypeError("block_size must be an integer")
    if block_size < 3 or block_size % 2 == 0:
        raise ValueError("block_size must be an odd integer >= 3")
    if not _is_number(c):
        raise TypeError("c must be a real number")
    if not np.isfinite(c):
        raise ValueError("c must be finite")

    lum = _to_luminance(image)
    pad = block_size // 2
    padded = np.pad(lum.astype(np.float64), pad, mode="edge")
    # 2D summed-area table (integral image) computes any window sum in O(1) per pixel.
    sat = np.pad(padded, ((1, 0), (1, 0))).cumsum(axis=0).cumsum(axis=1)
    local_mean = (
        sat[block_size:, block_size:]
        - sat[:-block_size, block_size:]
        - sat[block_size:, :-block_size]
        + sat[:-block_size, :-block_size]
    ) / (block_size * block_size)

    return _mask_to_binary(lum > (local_mean - float(c)), image.shape)
```

### 16.2 Quick-reference summary of all 6 functions

| Function | Parameters | RGB strategy | Output |
| :--- | :--- | :--- | :--- |
| `intensity_slice` | `image, lower, upper, mode="binary"` | BT.601 luminance mask | `255` in `[lower, upper]`, `0` or original outside |
| `extract_bit_plane` | `image, plane` (`0…7`) | Per-channel raw bits | `0` or `255` showing bit `plane` |
| `reconstruct_from_planes` | `image, planes` (iterable of `0…7`) | Per-channel raw bits | Original image keeping only bits in `planes` |
| `global_threshold` | `image, threshold` (`0…255`) | BT.601 luminance mask | `255` where `luminance > threshold`, else `0` |
| `otsu_threshold` | `image` | BT.601 luminance histogram | `255` / `0` split at optimal Otsu threshold |
| `adaptive_threshold` | `image, block_size=11, c=2.0` | BT.601 luminance integral image | `255` where `lum > local_mean - c`, else `0` |

### 16.3 Demo & presentation checklist

1. **Intensity slicing:** show `binary` vs `preserve` on a photo or X-ray to highlight a mid-tone band without losing context.
2. **Bit-plane slicing:** compare plane `7` (MSB, clear structure) against plane `0` (LSB, noise-like), then reconstruct from `[7, 6, 5]` (posterized compression) vs `range(8)` (lossless identity).
3. **Thresholding:** show `global_threshold` failing on a shadowed document photo, `otsu_threshold` finding the bimodal split automatically, and `adaptive_threshold` cleanly reading text across both shadowed and bright areas.
4. **Tests:** run `.\venv\Scripts\pytest.exe tests/test_slicing.py -v` to show all 80 tests passing.



