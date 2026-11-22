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
| `src/algorithms/slicing.py` | Now contains `intensity_slice` with `binary` + `preserve` modes and luminance-based RGB handling (Step 3). |
| `tests/test_slicing.py` | Exists but is **empty**. |
| `docs/math_formulas.md` | Empty (owned by Member 10, but we will add our formulas there at the end). |

What is missing versus the README:

- [x] Background-preserving mode for intensity slicing.
- [ ] Bit-plane extraction (`plane 0…7`).
- [ ] Reconstruction from selected bit planes.
- [ ] Global thresholding (fixed `T`).
- [ ] Otsu's automatic global threshold.
- [ ] Adaptive (local mean) thresholding.
- [x] RGB handling for intensity slicing.
- [ ] RGB handling for bit-plane slicing and thresholding.
- [x] Unit tests for intensity slicing (23 passing).
- [ ] Unit tests for bit-plane slicing and thresholding.
- [ ] Documentation of formulas.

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
| 4 | Implement bit-plane extraction and reconstruction | ⬜ |
| 5 | Implement global, Otsu, and adaptive thresholding | ⬜ |
| 6 | Write `pytest` tests for every function | 🟡 intensity slicing done (23 tests) |
| 7 | Add formulas to `docs/math_formulas.md`, demo checklist, commit & PR | ⬜ |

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

## 10. Appendix B — `intensity_slice` explained line by line

This is the function we wrote in Step 3. Open `src/algorithms/slicing.py` next to this
section.

### 10.1 The helpers

```python
_LUMA_R, _LUMA_G, _LUMA_B = 0.299, 0.587, 0.114
```

Constants (uppercase by convention). The leading underscore means "private to this
module".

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
- `astype(np.float32)` is essential: multiplying `uint8` by `0.299` would also work,
  but converting first makes the intent explicit and avoids surprises.

### 10.2 The main function

```python
def intensity_slice(image, lower, upper, mode="binary"):
```

Four parameters: the image, the band bounds, and the presentation mode. `mode` has a
default so old calls with three arguments still work.

```python
    _validate_image(image)

    if not isinstance(lower, (int, np.integer)):
        raise TypeError("lower must be an integer")
    if not isinstance(upper, (int, np.integer)):
        raise TypeError("upper must be an integer")
    if not 0 <= lower <= upper <= 255:
        raise ValueError("bounds must satisfy 0 <= lower <= upper <= 255")
    if mode not in _VALID_MODES:
        raise ValueError(f"mode must be one of {_VALID_MODES}, got {mode!r}")
```

- `(int, np.integer)` accepts both plain Python integers and NumPy integers.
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
$ .\venv\Scripts\pytest.exe -q
.......................                                                  [100%]
23 passed in 0.13s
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

### 13.11 What comes next

The same recipe will be applied to bit-plane slicing and thresholding as we implement
them. We will also add a test that reconstructing from all eight planes returns the
original image — the strongest possible correctness proof for that feature.



