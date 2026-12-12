# Bug Report — DIP Project (Module 10)

**Date:** 2026-12-12
**Branch under test:** `feat/member10-qa`
**Working tree:** current repository state (all six algorithm modules and both
Member 3 GUI panels are implemented)
**Severity:** Critical / High / Medium / Low / Info

Every defect below was reproduced against the current working tree. Defects
owned by other members that are already fixed in this tree are marked
**RESOLVED**; defects that still reproduce are marked **OPEN** with a
reproduction and an owning module. No defect is fixed in another member's code
by this audit (except the historical QA viewer fix recorded as BUG-03, which is
already present).

---

## Summary

| ID | Severity | Module | Title | Status |
|---|---|---|---|---|
| BUG-01 | High | Member 3 | Control and histogram panels were empty | **RESOLVED** (implemented) |
| BUG-02 | High | Process | `main` lacked the algorithm modules | **RESOLVED** (implemented in tree) |
| BUG-03 | Medium | Member 2 | Viewer crashed on second render after `clear()` | **FIXED by QA** |
| BUG-04 | Medium | Member 2 / 1 | Zoom above 100% cannot enlarge the image | OPEN (strict xfail) |
| BUG-05 | Medium | Member 1 | 16-bit images are silently truncated modulo 256 | OPEN |
| BUG-06 | Medium | Member 4 | RGB intensity transforms clip saturated colours | OPEN (design limitation) |
| BUG-07 | Low | Member 5 | Empty-image validation was inconsistent | **RESOLVED** |
| BUG-08 | Low | Member 5 | Otsu on a uniform non-zero image returns all white | OPEN (undefined case) |
| BUG-09 | Low | Member 4 | Results are truncated, not rounded, on `uint8` cast | OPEN (precision) |
| BUG-10 | Low | Member 1 | `get_image_info` labels any non-1-channel 3-D array as RGB | OPEN |
| BUG-11 | Low | Member 1 | `save_image` has no explicit 4-channel handling | OPEN |
| BUG-12 | Info | Process | Original `tests/test_algorithms.py` was empty | **RESOLVED** (suite added) |
| BUG-13 | Medium | Member 6 | CLAHE maps a constant image to an extreme value | OPEN (strict xfail) |
| BUG-14 | Low | Member 8 | Unsharp masking can lose one grey level on a constant image | OPEN |
| BUG-15 | Low | Member 7 | Float `kernel_size` raises a raw `TypeError` | OPEN |

Automated status: **824 passed, 2 xfailed, 0 failed, 0 skipped**. The two xfails
are BUG-04 and BUG-13, both `strict=True`.

---

## BUG-01 — Control panel and histogram panel were empty (RESOLVED)

**Severity:** High
**Owner:** Member 3
**Files:** `src/gui/control_panel.py`, `src/gui/histogram_panel.py`

**Original report (2026-12-06):** both files were 0 bytes; the main window showed
“Member 3 controls mount here” and “Member 3 histograms mount here”, and no
algorithm could be invoked from the GUI.

**Current verified state:** both panels are implemented and mounted by
`DIPStudioApp` (`src/gui/app.py:108–112`):

* `ControlPanel` builds **five** tabs: Point, Histogram, Smoothing, Sharpening,
  Noise. Each tab has parameters and Apply buttons routed through
  `DIPStudioApp.apply_operation`.
* `HistogramPanel` renders before/after luminance histograms with BT.601
  rounding and a “No image” empty state.

**Evidence:** `tests/test_gui_panels.py` (10 cases) passes, including
`test_control_panel_has_all_documented_tabs`,
`test_control_panel_applies_intensity_through_pipeline`,
`test_control_panel_applies_smoothing_with_selected_kernel`,
`test_control_panel_applies_histogram_equalization`, and
`test_histogram_panel_draws_original_and_processed`.

**Status: RESOLVED.** The histogram tab exposes global equalization only;
matching and CLAHE are available at the algorithm level but not on that tab.
This is a control-surface choice, not a missing algorithm.

---

## BUG-02 — `main` lacked the implemented algorithms (RESOLVED in tree)

**Severity:** High (process/integration risk)
**Owner:** Team lead / integration
**Files:** `src/algorithms/*`, `README.md`

**Original report (2026-12-06):** on `main`, the algorithm files were 0 bytes
while the README described them as part of the project.

**Current verified state:** all six modules are implemented and exercised in the
current working tree: `intensity.py`, `slicing.py`, `histogram.py`,
`smoothing.py`, `sharpening.py`, `noise.py`. The suite collects 826 cases and
executes all of them.

**Status: RESOLVED for the working tree under test.** Whether the team merges
this tree into `main` is a process decision outside Module 10's scope. Module 10
did not modify `main`, `README.md` or any algorithm module.

---

## BUG-03 — Viewer crashes on the second render after `clear()` (FIXED by QA)

**Severity:** Medium
**Owner:** Member 2
**File:** `src/gui/image_viewer.py`, `ImageViewer._render_images`
**Status:** **FIXED by QA**, regression test present.

**Symptom (before fix):**

```text
_tkinter.TclError: image "pyimage1" doesn't exist
```

**Root cause:** `CTkLabel.configure(image=None)` updates the CTk wrapper but does
not clear the underlying `tkinter.Label` `-image` option. The old `CTkImage`
(and its `PhotoImage`) was released before the label stopped referencing it.

**Fix (already in tree):** clear the underlying label image explicitly, keep the
previous `CTkImage` alive until the label has switched, then release it.

**Regression test:** `tests/test_gui.py::test_viewer_can_render_clear_and_render_again`
— PASSED (three render/clear cycles).

---

## BUG-04 — Zoom above 100% cannot enlarge the image

**Severity:** Medium
**Owner:** Member 2 (viewer) / Member 1 (`to_ctk_image`)
**Files:** `src/gui/image_viewer.py`, `src/core/image_io.py::to_ctk_image`
**Status:** OPEN; automated strict xfail.

**Expected:** `ImageViewer` advertises `MIN_ZOOM=0.2`, `MAX_ZOOM=4.0`; pressing
`+` above 100% should enlarge the displayed image.

**Actual:** `to_ctk_image` computes `scale = min(max_w/w, max_h/h, 1.0)`, so it
never upscales. The zoom label changes to 125%–400%, but the rendered image
stays at its native size.

**Reproduction:**

```python
import numpy as np
from src.gui.app import DIPStudioApp

app = DIPStudioApp(); app.withdraw(); app.update()
img = np.zeros((40, 40, 3), np.uint8)
app.viewer.set_images(img, img); app.update()
before = app.viewer._ctk_images[0]._size
app.viewer.zoom_in(); app.update()
print(before, app.viewer._ctk_images[0]._size)   # (40, 40) (40, 40)
```

**Test:** `tests/test_gui.py::test_viewer_zoom_above_100_percent_enlarges_image`
is `xfail(strict=True)`; it is the only GUI xfail.

**Suggested fix:** allow upscaling when fit-to-screen is off and the user has
explicitly zoomed; keep the `1.0` cap only for fit-to-screen.

---

## BUG-05 — 16-bit images are silently truncated modulo 256

**Severity:** Medium
**Owner:** Member 1
**File:** `src/core/image_io.py::load_image`

**Expected:** A safe loader should scale 16-bit data to 8-bit or reject an
unsupported bit depth with a clear error.

**Actual:** `img.astype(np.uint8)` wraps values modulo 256. Example:
`[0, 256, 65535]` (uint16) loads as `[0, 0, 255]`; 256 becomes 0 instead of 1.

**Reproduction:**

```python
from PIL import Image
import numpy as np
from src.core import image_io

arr = np.array([[0, 256, 65535]], dtype=np.uint16)
Image.fromarray(arr).save("i16.png")
print(image_io.load_image("i16.png"))   # [[0 0 255]]
```

**Impact:** 16-bit PNG/TIFF images are silently corrupted. The project contract
is 8-bit, but the loader does not document or enforce that scope.

**Suggested fix:** inspect `img.dtype`; if not `uint8`, either scale with a
documented bit-depth conversion or raise `ValueError("Only 8-bit images are
supported")`.

---

## BUG-06 — RGB intensity transforms clip saturated colours

**Severity:** Medium (mathematical/design limitation)
**Owner:** Member 4
**File:** `src/algorithms/intensity.py::apply_to_luminance`

**Expected (if “negative” means a photographic negative):** `255 - r`
independently per channel, or a luminance inversion that preserves
`Y_out = 255 - Y_in`.

**Actual:** RGB is converted to YCrCb, the transform is applied to Y, and the
result is converted back. For saturated colours the reconstructed channels are
clipped to `[0,255]`, so `Y_out ≠ 255 - Y_in`.

Actual examples:

| Input | Y in | Output | Y out | Y in + Y out |
|---|---:|---|---:|---:|
| (255,0,0) | 76.245 | (255,103,103) | 148.448 | 224.693 |
| (0,255,0) | 149.685 | (0,211,0) | 123.857 | 273.542 |
| (0,0,255) | 29.070 | (197,197,255) | 203.612 | 232.682 |
| (128,128,128) | 128.000 | (127,127,127) | 127.000 | 255.000 |

**Impact:** The output is not the colour complement for saturated images; neutral
pixels behave correctly within rounding.

**Suggested fix:** decide and document the intended semantics (luminance-only
versus per-channel), and expose it in the UI and math docs.

---

## BUG-07 — Empty-image validation was inconsistent in slicing (RESOLVED)

**Severity:** Low
**Owner:** Member 5
**File:** `src/algorithms/slicing.py::_validate_image`

**Original report (2026-12-06):** `global_threshold` and `otsu_threshold`
returned empty arrays (Otsu emitted a divide warning), while
`adaptive_threshold` raised an internal `np.pad` error.

**Current verified state:** `_validate_image` now checks `image.size == 0` and
raises `ValueError("image cannot be empty")` for every public slicing function.
`tests/test_slicing.py::test_all_slicing_functions_reject_empty_image`
(6 parametrized cases) passes.

**Status: RESOLVED.**

---

## BUG-08 — Otsu on a uniform non-zero image returns all white

**Severity:** Low (undefined mathematical case)
**Owner:** Member 5
**File:** `src/algorithms/slicing.py::otsu_threshold`

**Expected:** Otsu's between-class variance is zero for every threshold when the
image has a single intensity class; the method is undefined. A robust
implementation should document or explicitly handle this case.

**Actual:** For a uniform 128 image, all between-class variances are 0,
`np.argmax` returns 0, and `global_threshold(image, 0)` maps every pixel to 255.
For a uniform 0 image the result is all 0. Both are deterministic but not
meaningful.

**Reproduction:**

```python
import numpy as np
from src.algorithms import slicing

print(np.unique(slicing.otsu_threshold(np.full((4, 4), 128, np.uint8))))  # [255]
```

**Test:** `test_otsu_uniform_image_has_deterministic_output` passes by checking
determinism, not correctness of the threshold.

**Suggested fix:** detect zero total variance and return a documented fallback,
or raise a clear `ValueError`.

---

## BUG-09 — Truncation instead of rounding on `uint8` cast

**Severity:** Low (precision)
**Owner:** Member 4
**Files:** `src/algorithms/intensity.py` and any module using
`np.clip(...).astype(np.uint8)` after float math

**Expected:** Mathematically, `127.5` is usually rounded to `128` (or a
documented rounding rule).

**Actual:** `np.clip(...).astype(np.uint8)` truncates toward zero. Example:
contrast stretching `r=125, r1=50, r2=200, s1=0, s2=255` gives ideal `127.5`,
actual `127`.

**Impact:** ≤1 grey level per pixel. Tests use a tolerance of one level where a
formula produces non-integers. Note that `smoothing.convert_result` and the
histogram module use `np.rint` and therefore *do* round; the truncation report
applies to intensity and sharpening.

**Suggested fix:** use `np.clip(np.rint(result), 0, 255).astype(np.uint8)` if
exact rounding is desired; otherwise document truncation.

---

## BUG-10 — `get_image_info` labels 2-channel arrays as RGB

**Severity:** Low
**Owner:** Member 1
**File:** `src/core/image_io.py::get_image_info`

**Expected:** Channel count and mode should reflect the actual array:
1 → Grayscale, 3 → RGB, 2 → e.g. “2-channel”, 4 → RGBA.

**Actual:** `ch = 1 if img.ndim == 2 else img.shape[2]`; mode is
`"Grayscale" if ch == 1 else "RGB"`. A `(H,W,2)` array reports
`channels=2, mode="RGB"`.

**Reproduction:**

```python
import numpy as np
from src.core import image_io

print(image_io.get_image_info(np.zeros((4, 4, 2), np.uint8)))
# {'width': 4, 'height': 4, 'channels': 2, 'mode': 'RGB', 'dtype': 'uint8'}
```

**Impact:** Minor misreporting; the normal loader path produces 2-D or 3-channel
RGB, so this is a public-API edge case.

**Suggested fix:** map channel counts explicitly and reject unsupported ones.

---

## BUG-11 — `save_image` has no explicit 4-channel handling

**Severity:** Low
**Owner:** Member 1
**File:** `src/core/image_io.py::save_image`

**Expected:** A 4-channel RGBA array should either be converted correctly
(RGBA→BGRA for OpenCV) or rejected with a clear error.

**Actual:** Only 3-channel RGB is converted to BGR. Any other array is passed
directly to `cv2.imwrite`. A 4-channel RGBA array would be interpreted as BGRA,
producing wrong colours/alpha.

**Impact:** Low in the current GUI because `load_image` drops alpha, so the
pipeline normally holds 2-D or 3-channel arrays. Still a public-API hazard.

**Suggested fix:** handle `shape[2] == 4` explicitly or raise
`ValueError("Unsupported channel count")`.

---

## BUG-12 — Original test file was empty (RESOLVED)

**Severity:** Info (process/documentation)
**Owner:** Module 10
**File:** `tests/test_algorithms.py`

**Original report:** the file was 0 bytes on `main` and `origin/dev`, while the
README claimed it verified every algorithm.

**Current verified state:** `tests/test_algorithms.py` is an index docstring.
The real suite is split across 12 files and collects **826 cases / 281 test
functions**, all executed in this cycle.

**Status: RESOLVED.**

---

## BUG-13 — CLAHE maps a constant image to an extreme value

**Severity:** Medium (algorithm edge case)
**Owner:** Member 6
**File:** `src/algorithms/histogram.py`, `_clip_and_redistribute_histogram` and
`_build_equalization_lut`
**Status:** OPEN; automated strict xfail.

**Expected:** Contrast-limited adaptive histogram equalization of a constant
image should be a no-op: every pixel has the same intensity, so no contrast can
be gained.

**Actual:** For a constant tile, the single occupied bin is clipped and the
excess is redistributed uniformly over all 256 bins. The equalization LUT then
maps the constant level to an extreme value. Example:

```python
import numpy as np
from src.algorithms import histogram

constant = np.full((16, 16), 42, dtype=np.uint8)
print(np.unique(histogram.clahe(constant, clip_limit=2.0, tile_grid_size=(8, 8))))
# [255]
```

**Impact:** Uniform regions (sky, walls, backgrounds) can be blown out to white
or black by CLAHE. This is a real visual defect, not just an academic edge case.

**Test:** `tests/test_histogram.py::test_clahe_constant_image_is_unchanged` is
`xfail(strict=True)`.

**Suggested fix:** when a tile has a single occupied intensity, keep the identity
LUT for that tile. Alternatively, redistribute excess only over bins that can
receive it without changing the mapping of an occupied singleton.

---

## BUG-14 — Unsharp masking can lose one grey level on a constant image

**Severity:** Low (precision)
**Owner:** Member 8
**File:** `src/algorithms/sharpening.py::unsharp_masking`

**Expected:** The unsharp mask of a constant image is exactly zero, so the output
should equal the input.

**Actual:** Float32 arithmetic plus truncation can produce `input - 1`:

```python
import numpy as np
from src.algorithms import sharpening

print(np.unique(sharpening.unsharp_masking(np.full((7, 9), 77, np.uint8))))
# [76]
```

Some constants (for example 100) are preserved; the error is data-dependent and
bounded by one grey level. `laplacian_sharpening` preserves constants exactly.

**Impact:** ≤1 grey level on a no-op path; visually negligible.

**Test:** `tests/test_sharpening.py` checks the behaviour is within one level
(`test_unsharp_masking_constant_image_quantisation_is_at_most_one_level`).

**Suggested fix:** cast with `np.rint` before `astype(np.uint8)`, or compute the
blur in float64 for the masking step.

---

## BUG-15 — Float `kernel_size` raises a raw `TypeError` in smoothing

**Severity:** Low (API robustness)
**Owner:** Member 7
**File:** `src/algorithms/smoothing.py::pad_image` / `get_windows`

**Expected:** A non-integer `kernel_size` should be rejected with the documented
`ValueError("Kernel size must be 3, 5, or 7")`.

**Actual:** `3.0 in (3, 5, 7)` is `True` because `3.0 == 3`, so validation passes;
the value then reaches `np.pad`, which raises a low-level
`TypeError: pad_width must be of integral type` (the exact message depends on the
NumPy version).

**Reproduction:**

```python
import numpy as np
from src.algorithms import smoothing

smoothing.gaussian_filter(np.zeros((5, 5), np.uint8), kernel_size=3.0)
# TypeError: 'float' object cannot be interpreted as an integer
```

**Impact:** A caller passing a float (common when reading a UI value) receives an
implementation detail instead of a clear validation error.

**Test:** `tests/test_smoothing.py` records the current behaviour in
`test_pad_image_float_kernel_size_is_not_validated_cleanly` and
`test_filters_reject_float_kernel_size_with_type_error`.

**Suggested fix:** add `and isinstance(kernel_size, (int, np.integer)) and not
isinstance(kernel_size, bool)` to the membership check.

---

## Recommendations

1. **Fix BUG-13** first: CLAHE on uniform regions is a visible defect and is
   already captured by a strict xfail.
2. **Fix BUG-04** with an explicit `allow_upscale` policy in `to_ctk_image` or
   the viewer; keep the strict xfail until then.
3. **Decide the 16-bit policy** for `load_image` (scale or reject) and add a
   test (BUG-05).
4. **Document RGB negative semantics** in the UI/math docs, or add a per-channel
   mode (BUG-06).
5. **Clamp `kernel_size` types** in smoothing to avoid raw NumPy errors
   (BUG-15).
6. **Use `np.rint`** consistently if one-grey-level exactness is required
   (BUG-09, BUG-14).
7. **Map channel counts explicitly** in `get_image_info`/`save_image`
   (BUG-10, BUG-11).
8. Keep both `xfail(strict=True)` markers so a silent fix is reported as XPASS
   and forces the tests to be updated.
