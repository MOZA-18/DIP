# Bug Report — DIP Project (Module 10)

**Date:** 2026-12-06  
**Branch:** `qa/module-10`  
**Severity:** Critical / High / Medium / Low / Info

Bugs are reported with actual reproduction evidence. Bugs owned by other
modules are documented and, where necessary and minimal, fixed by QA with the
fix clearly marked. No large refactoring was performed.

---

## Summary

| ID | Severity | Module | Title | Status |
|---|---|---|---|---|
| BUG-01 | High | Member 3 | Control panel and histogram panel are empty; algorithms unreachable from GUI | OPEN (not implemented) |
| BUG-02 | High | Process / integration | `main` lacks the implemented algorithms; README claims they exist | OPEN (merge/document) |
| BUG-03 | Medium | Member 2 | Viewer crashes on the second render after `clear()` | **FIXED by QA** |
| BUG-04 | Medium | Member 2 | Zoom above 100% cannot enlarge the image | OPEN |
| BUG-05 | Medium | Member 1 | 16-bit images are silently truncated modulo 256 | OPEN |
| BUG-06 | Medium | Member 4 | RGB negative/gamma/log clip saturated colours; not an exact luminance complement | OPEN (design limitation) |
| BUG-07 | Low | Member 5 | Empty-image validation is inconsistent; Otsu divide warning | OPEN |
| BUG-08 | Low | Member 5 | Otsu on a uniform non-zero image returns all white | OPEN (undefined case) |
| BUG-09 | Low | Member 4 | Results are truncated, not rounded, when cast to `uint8` | OPEN (precision) |
| BUG-10 | Low | Member 1 | `get_image_info` labels any non-1-channel 3-D array as RGB | OPEN |
| BUG-11 | Low | Member 1 | `save_image` has no explicit 4-channel handling | OPEN |
| BUG-12 | Info | Process | Original `tests/test_algorithms.py` was empty; README claimed a full suite | **FIXED by QA** |

---

## BUG-01 — Control panel and histogram panel are empty

**Severity:** High  
**Owner:** Member 3  
**Files:** `src/gui/control_panel.py`, `src/gui/histogram_panel.py`  
**Functions:** none (files are 0 bytes)

**Expected:** The main window provides tabs for Point, Histogram, Smoothing,
Sharpening and Noise, with sliders/dropdowns and Apply buttons, plus live
before/after histograms. Applying a control calls
`DIPStudioApp.apply_operation(...)`.

**Actual:** Both files are 0 bytes. `DIPStudioApp` shows placeholder labels:
“Member 3 controls mount here” and “Member 3 histograms mount here”. No
algorithm can be invoked from the GUI.

**Reproduction:**
1. `python main.py`
2. Open an image.
3. Look at the left/right panels: only placeholders; no controls.

**Impact:** The application cannot demonstrate any DIP algorithm through its
GUI. This blocks the full end-to-end workflow and the live histogram feature.

**Suggested fix:** Implement `ControlPanel` and `HistogramPanel`, then call
`app.mount_control_panel(panel)` / `app.mount_histogram_panel(panel)`. Wire each
Apply action to `app.apply_operation(func, ...)`. Use the existing pipeline and
viewer; no core changes needed.

**QA action:** None; documented as NOT IMPLEMENTED/BLOCKED. No fake controls were
created.

---

## BUG-02 — `main` lacks implemented algorithms; README overstates completeness

**Severity:** High (process/integration risk)  
**Owner:** Team lead / integration  
**Files:** `src/algorithms/intensity.py`, `src/algorithms/slicing.py`,
`README.md`

**Expected:** The default branch contains the algorithm work that the README
describes, or the README clearly marks it as pending.

**Actual:** On `main` (`9ef7f04`), `intensity.py`, `slicing.py`,
`histogram.py`, `smoothing.py`, `sharpening.py` and `noise.py` are all 0-byte
files. `origin/dev` (`e87194e`) contains real `intensity.py` and `slicing.py`
implementations plus slicing math docs. The README describes all modules as
part of the project and says `tests/test_algorithms.py` verifies every module.

**Reproduction:**
```bash
git show main:src/algorithms/intensity.py      # empty
git show origin/dev:src/algorithms/intensity.py  # implementation
git diff --stat main origin/dev
```
Output includes:
```text
 src/algorithms/intensity.py | 165 +++++++++++++++++++++
 src/algorithms/slicing.py   | 211 +++++++++++++++++++++++++++++
 docs/math_formulas.md       | 166 +++++++++++++++++++++++++
```

**Impact:** Anyone testing `main` sees a GUI shell with no algorithms and may
incorrectly report the project as empty. Conversely, the README may lead a
reviewer to believe all modules are complete.

**Suggested fix:** Review and merge `origin/dev` into `main` (QA already merged
it into `qa/module-10` for testing), then update the README status table to mark
Histogram/Smoothing/Sharpening/Noise and the control/histogram panels as
pending.

**QA action:** Created `qa/module-10` and merged `origin/dev`; did not modify
`main` or `origin/dev`.

---

## BUG-03 — Viewer crashes on the second render after `clear()` (FIXED)

**Severity:** Medium  
**Owner:** Member 2  
**File:** `src/gui/image_viewer.py`, `ImageViewer._render_images`  
**Status:** **FIXED by QA**, regression test added.

**Expected:** Rendering an image, clearing the viewer, and rendering another
image works repeatedly.

**Actual (before fix):**
```text
_tkinter.TclError: image "pyimage1" doesn't exist
```
Reproduction:
```python
import numpy as np
from src.gui.app import DIPStudioApp
app = DIPStudioApp(); app.withdraw(); app.update()
img = np.zeros((10, 10, 3), dtype=np.uint8)
app.viewer.set_images(img, img); app.update()
app.viewer.clear(); app.update()
app.viewer.set_images(img, img); app.update()   # TclError before fix
```

**Root cause:** `CTkLabel.configure(image=None)` updates the CTk wrapper but
does not clear the underlying `tkinter.Label` `-image` option. The old
`CTkImage` (and its `PhotoImage`) was released before the label stopped
referencing it, so the next render referenced a deleted Tk image.

**Fix applied:**
* clear the underlying label image explicitly:
  `label._label.configure(image="")`;
* then configure the CTk label and release the old `CTkImage`;
* on the non-empty path, keep the previous `CTkImage` alive until the label has
  switched to the new one.

Public interfaces unchanged. The fix is at `src/gui/image_viewer.py:115–123`
(clear path) and `src/gui/image_viewer.py:132–134` (keep-alive on the render
path).

**Regression test:** `tests/test_gui.py::test_viewer_can_render_clear_and_render_again`
(three render/clear cycles) — PASSED.

**Recommendation:** Member 2 should review the use of the private `_label`
attribute; a public “clear image” helper in CustomTkinter is not available in
6.0.0.

---

## BUG-04 — Zoom above 100% cannot enlarge the image

**Severity:** Medium  
**Owner:** Member 2 (viewer) / Member 1 (`to_ctk_image`)  
**Files:** `src/gui/image_viewer.py`, `src/core/image_io.py::to_ctk_image`  
**Status:** OPEN; automated xfail.

**Expected:** `ImageViewer` advertises `MIN_ZOOM=0.2`, `MAX_ZOOM=4.0`; pressing
`+` above 100% should enlarge the displayed image.

**Actual:** `to_ctk_image` computes
`scale = min(max_w/w, max_h/h, 1.0)`, so it never upscales. The zoom label
changes to 125%–400%, but the rendered image stays at its native size.

**Reproduction:**
```python
import numpy as np
from src.gui.app import DIPStudioApp
app = DIPStudioApp(); app.withdraw(); app.update()
img = np.zeros((40, 40, 3), np.uint8)
app.viewer.set_images(img, img); app.update()
before = app.viewer._ctk_images[0]._size
app.viewer.zoom_in(); app.update()
print(before, app.viewer._ctk_images[0]._size)  # (40,40) (40,40)
```

**Test:** `tests/test_gui.py::test_viewer_zoom_above_100_percent_enlarges_image`
is marked `xfail(strict=True)`.

**Suggested fix:** Allow upscaling when `_fit_to_screen` is false and the user
has explicitly zoomed; keep the 1.0 cap only for fit-to-screen. Alternatively
add an `allow_upscale` parameter to `to_ctk_image` and pass
`allow_upscale=not self._fit_to_screen`.

---

## BUG-05 — 16-bit images are silently truncated modulo 256

**Severity:** Medium  
**Owner:** Member 1  
**File:** `src/core/image_io.py::load_image`

**Expected:** A safe loader should either scale 16-bit data to 8-bit or reject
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
print(image_io.load_image("i16.png"))  # [[0 0 255]]
```

**Impact:** 16-bit PNG/TIFF images are silently corrupted. The README's algorithm
contract is 8-bit, but the loader does not document or enforce that scope.

**Suggested fix:** Inspect `img.dtype`; if not `uint8`, either:
* scale: `cv2.convertScaleAbs(img, alpha=255.0/img.max())` (or a documented
  bit-depth conversion), or
* raise `ValueError("Only 8-bit images are supported")`.
Document the choice in `load_image`.

---

## BUG-06 — RGB intensity transforms clip saturated colours

**Severity:** Medium (mathematical/design limitation)  
**Owner:** Member 4  
**File:** `src/algorithms/intensity.py::apply_to_luminance`

**Expected (if “negative” is interpreted as a photographic negative):**
`s = 255 - r` independently for R, G and B, or a luminance inversion that
preserves `Y_out = 255 - Y_in`.

**Actual:** The function converts RGB→YCrCb, applies the transform to Y, and
converts back. For saturated colours, the reconstructed RGB values are clipped
to [0,255], so `Y_out ≠ 255 - Y_in`.

Actual examples:

| Input | Y in | Output | Y out | Y in + Y out |
|---|---:|---|---:|---:|
| (255,0,0) | 76.245 | (255,103,103) | 148.448 | 224.693 |
| (0,255,0) | 149.685 | (0,211,0) | 123.857 | 273.542 |
| (0,0,255) | 29.070 | (197,197,255) | 203.612 | 232.682 |
| (128,128,128) | 128.000 | (127,127,127) | 127.000 | 255.000 |

**Impact:** The output is not the colour complement for saturated images; the
name “negative” can mislead users. Neutral pixels behave correctly.

**Suggested fix:** Decide and document the intended semantics:
* luminance-only inversion (current) — document the gamut limitation, or
* per-channel negative — apply `255 - image` to all channels, which is exact but
  changes hue behaviour.
If a luminance-only mode is kept, expose it as such in the UI and docs.

**QA action:** Documented as a mathematical limitation; neutral-pixel tests
verify the exact path. No algorithm rewrite.

---

## BUG-07 — Empty-image validation is inconsistent in slicing

**Severity:** Low  
**Owner:** Member 5  
**File:** `src/algorithms/slicing.py::_validate_image` and public functions

**Expected:** All public slicing functions should handle empty arrays
consistently, preferably with `ValueError` (as intensity does).

**Actual:**
* `global_threshold(np.zeros((0,0),uint8), 128)` → empty `(0,0)` array.
* `otsu_threshold` → empty array plus
  `RuntimeWarning: invalid value encountered in divide`.
* `adaptive_threshold` → `ValueError: can't extend empty axis 0 using modes
  other than 'constant' or 'empty'` from `np.pad`.
* `intensity` rejects empty with `ValueError("Image cannot be empty.")`.

**Reproduction:** see `docs/qa/test-results.md` §4.2.

**Suggested fix:** Add `if image.size == 0: raise ValueError("Image cannot be
empty.")` to `_validate_image`. This is a one-line, interface-preserving change.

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
print(np.unique(slicing.otsu_threshold(np.full((4,4),128,np.uint8))))  # [255]
```

**Suggested fix:** Detect zero total variance (or empty class weights) and
either return a documented fallback (e.g., threshold 0) or raise a clear
`ValueError`. Document the choice.

---

## BUG-09 — Truncation instead of rounding on `uint8` cast

**Severity:** Low (precision)  
**Owner:** Member 4  
**Files:** `src/algorithms/intensity.py` (and any algorithm using
`.astype(np.uint8)` after float math)

**Expected:** Mathematically, `127.5` is usually rounded to `128` (or a
documented rounding rule).

**Actual:** `np.clip(...).astype(np.uint8)` truncates toward zero. Example:
contrast stretching `r=125, r1=50, r2=200, s1=0, s2=255` gives ideal `127.5`,
actual `127`. Gamma/log results can similarly be one level below the rounded
value.

**Impact:** ≤1 grey level per pixel; acceptable for display but should be
documented. Tests use a tolerance of 1.

**Suggested fix:** If exact rounding is desired, use
`np.clip(np.rint(result), 0, 255).astype(np.uint8)`. Otherwise document
truncation in the math docs (already done in `docs/math/`).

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
print(image_io.get_image_info(np.zeros((4,4,2), np.uint8)))
# {'channels': 2, 'mode': 'RGB', ...}
```

**Impact:** Minor misreporting; the normal loader path produces 2-D or 3-D RGB,
so this is mostly a public-API edge case.

**Suggested fix:** Map channel counts explicitly and reject unsupported ones.

---

## BUG-11 — `save_image` has no explicit 4-channel handling

**Severity:** Low  
**Owner:** Member 1  
**File:** `src/core/image_io.py::save_image`

**Expected:** A 4-channel RGBA array should either be converted correctly
(RGBA→BGRA for OpenCV) or rejected with a clear error.

**Actual:** Only 3-channel RGB is converted to BGR. Any other array is passed
directly to `cv2.imwrite`. A 4-channel RGB A array would be interpreted as
BGRA by OpenCV, producing wrong colours/alpha.

**Impact:** Low in the current GUI because `load_image` drops alpha, so the
pipeline normally holds 2-D or 3-channel arrays. Still a public-API hazard.

**Suggested fix:** Handle `shape[2] == 4` explicitly or raise
`ValueError("Unsupported channel count")`.

---

## BUG-12 — Original test file was empty; README claimed a full suite (FIXED)

**Severity:** Info (process/documentation)  
**Owner:** Module 10 / README  
**File:** `tests/test_algorithms.py`

**Expected:** The README says `tests/test_algorithms.py` verifies shapes, dtypes
and value ranges for every algorithm.

**Actual:** The file was 0 bytes on both `main` and `origin/dev`. No automated
verification existed.

**Fix by QA:** Added a split pytest suite (204 cases) and converted
`test_algorithms.py` into an index docstring pointing to the new files. The
README should be updated to describe the split suite and the actual module
status.

---

## Recommendations

1. **Merge `origin/dev` into `main`** after review, or explicitly mark the
   algorithm work as pending in the README.
2. **Implement Member 3's control/histogram panels** next; without them the GUI
   cannot exercise any algorithm.
3. **Fix BUG-04** in the viewer with an explicit `allow_upscale` policy.
4. **Decide 16-bit policy** for `load_image` (scale or reject) and add a test.
5. **Document RGB negative semantics** in the UI/math docs; consider a
   per-channel negative option.
6. **Add empty-image validation** to slicing (one line).
7. **Use `np.rint`** if exact rounding is desired; otherwise keep the documented
   truncation.
8. Keep the `xfail(strict=True)` test for BUG-04 so a fix is noticed.
