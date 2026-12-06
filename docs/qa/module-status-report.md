# Module Status Report — DIP Project

**Project:** Spatial Domain Image Enhancement Studio  
**QA owner:** Module 10 (QA Testing, Math Docs & Demo)  
**Audit date:** 2026-12-06  
**Audited branch:** `qa/module-10` (integration branch created by QA)  
**Repository HEAD at audit:** `e4b6760` (`Merge remote-tracking branch 'origin/dev' into qa/module-10`)

---

## 1. Executive summary

The repository is a 10-member collaborative DIP project. The checked-out `main`
branch and the remote `origin/dev` branch did **not** contain the same work:

* `main` contained the core pipeline, image I/O, the main CustomTkinter window and
  the image viewer. It did **not** contain any algorithm implementation.
* `origin/dev` contained working `intensity.py` and `slicing.py` implementations
  plus slicing math documentation. It did **not** contain the Member 2 GUI work.
* QA created `qa/module-10` and merged `origin/dev` into `main` so that the real
  implemented algorithms and the real GUI could be tested together. No existing
  work was discarded.

After the merge, the project has **two implemented algorithm modules**
(Intensity and Slicing), a working core pipeline, and a working GUI shell. The
Histogram, Smoothing, Sharpening and Noise algorithm modules are **empty files
(0 bytes)** and the GUI control/histogram panels are also **empty files (0 bytes)**.
The README describes the intended complete system, not the actual state of the
repository; QA added a status banner at the top of `README.md` that points
readers to this report.

**Verified test result on `qa/module-10`:** `204` tests collected, `203` passed,
`1` expected failure (`xfail`, known zoom defect), `0` failed, `0` errors,
`0` skipped. See `docs/qa/test-results.md` and `docs/qa/pytest-output.txt`.

> This report deliberately does **not** treat empty modules as complete. A
> module is only marked COMPLETE when its implementation exists and was exercised.

---

## 2. Status legend

| Status | Meaning |
|---|---|
| **COMPLETE** | Main functionality is implemented and sufficiently integrated; exercised by tests. |
| **PARTIALLY COMPLETE** | Some functionality exists, but important parts are missing or not integrated. |
| **NOT IMPLEMENTED** | No meaningful implementation exists (for example, a 0-byte file). |
| **BLOCKED** | Implementation or testing depends on unavailable components. |
| **NEEDS VERIFICATION** | Implementation exists, but correctness was not established at audit time. |

---

## 3. Summary table

| # | Member / module | Files audited | Status on `main` | Status on `origin/dev` | Status after QA merge | Evidence |
|---|---|---|---|---|---|---|
| 1 | Team Lead: pipeline + image I/O | `src/core/pipeline.py` (2,698 B), `src/core/image_io.py` (1,531 B) | COMPLETE (8-bit path) | Same core | COMPLETE (8-bit path); 16-bit I/O limitation | 19 pipeline tests + 13 I/O tests pass; manual 16-bit probe fails |
| 2 | Main window + viewer | `src/gui/app.py` (8,856 B), `src/gui/image_viewer.py` (5,532 B after QA fix) | PARTIALLY COMPLETE | GUI absent/empty | PARTIALLY COMPLETE; viewer clear bug fixed; zoom >100% defect | 15 GUI tests: 14 pass, 1 xfail for zoom |
| 3 | Controls + histogram UI | `src/gui/control_panel.py` (0 B), `src/gui/histogram_panel.py` (0 B) | NOT IMPLEMENTED | NOT IMPLEMENTED | NOT IMPLEMENTED | Files are 0 bytes; app shows placeholders only |
| 4 | Point Processing I: Intensity | `src/algorithms/intensity.py` | NOT IMPLEMENTED (0 B) | COMPLETE implementation | COMPLETE implementation; **not wired to GUI** | 48 tests + math checks pass |
| 5 | Point Processing II: Slicing | `src/algorithms/slicing.py` | NOT IMPLEMENTED (0 B) | COMPLETE implementation | COMPLETE implementation; **not wired to GUI** | 80 tests + math checks pass |
| 6 | Histogram processing | `src/algorithms/histogram.py` | NOT IMPLEMENTED (0 B) | NOT IMPLEMENTED (0 B) | NOT IMPLEMENTED | No functions, no tests possible |
| 7 | Spatial smoothing | `src/algorithms/smoothing.py` | NOT IMPLEMENTED (0 B) | NOT IMPLEMENTED (0 B) | NOT IMPLEMENTED | No functions, no tests possible |
| 8 | Sharpening + edges | `src/algorithms/sharpening.py` | NOT IMPLEMENTED (0 B) | NOT IMPLEMENTED (0 B) | NOT IMPLEMENTED | No functions, no tests possible |
| 9 | Noise + adaptive denoising | `src/algorithms/noise.py` | NOT IMPLEMENTED (0 B) | NOT IMPLEMENTED (0 B) | NOT IMPLEMENTED | No functions, no tests possible |
| 10 | QA, math docs, demo | `tests/`, `docs/qa/`, `docs/math/`, `docs/demo/` | Stub only (`tests/test_algorithms.py` 0 B) | Stub only | COMPLETE QA deliverables | 204 tests collected; docs + executable demo created |

---

## 4. Module-by-module audit

### 4.1 Member 1 — Core pipeline and image I/O

**Responsibility:** sequential enhancement pipeline, undo/redo history, safe image
loading/saving, NumPy ↔ CTkImage conversion.

**Implemented:**
* `ImagePipeline.load`, `apply`, `undo`, `redo`, `reset`, `has_image`,
  `can_undo`, `can_redo`, `history`.
* Shape/dtype contract enforcement in `apply`: result must be `np.ndarray`, same
  shape; non-`uint8` results are clipped and cast.
* Copy-on-load and copy-on-apply semantics (caller arrays are not mutated).
* `load_image` (BGR→RGB, BGRA→RGB, grayscale), `save_image` (RGB→BGR),
  `to_ctk_image` (aspect-preserving downscale), `get_image_info`.
* `main.py` entry point creates `DIPStudioApp` and calls `mainloop`.

**Missing / limitations:**
* 16-bit images are silently cast to `uint8` modulo 256 instead of being scaled
  or rejected (confirmed: 256 → 0, 65535 → 255). See BUG-05.
* `get_image_info` treats any 3-D image whose channel count is not 1 as “RGB”,
  including 2-channel arrays (minor).
* `save_image` does not explicitly handle 4-channel arrays (the loader drops
  alpha, so this is not reachable through the normal GUI path).

**Dependencies:** NumPy, OpenCV, Pillow, CustomTkinter (only for `CTkImage`).

**Interfaces:** `ImagePipeline`, `load_image`, `save_image`, `to_ctk_image`,
`get_image_info`.

**Integration status:** pipeline is used by the GUI and by tests; I/O is used by
the GUI open/save actions. Core functionality is integrated.

**Testable:** all of the above; 19 pipeline tests and 13 I/O tests pass.

**Status:** **COMPLETE** for the stated 8-bit contract. 16-bit input is a
documented limitation (BUG-05), not a verified feature.

---

### 4.2 Member 2 — Main window and image viewer

**Responsibility:** main CustomTkinter window, toolbar, side-by-side original /
processed viewer, zoom/fit controls, theme toggle.

**Implemented:**
* `DIPStudioApp`: window title/size, toolbar with Open, Save, Reset, Undo, Redo,
  theme toggle; status bar; sidebar/histogram placeholder slots; mount hooks
  (`mount_control_panel`, `mount_histogram_panel`); generic
  `apply_operation(func, ...)` adapter that runs an algorithm through the
  pipeline and refreshes the viewer.
* `ImageViewer`: original/processed panels, fit-to-screen, zoom in/out, zoom
  limits 0.2–4.0, debounced resize rendering.
* Open/save error handling through message boxes; button enable/disable logic.

**Missing / limitations:**
* Zoom above 100% cannot enlarge the image because `to_ctk_image` caps the
  scale at `1.0`; `MAX_ZOOM = 4.0` is therefore not fully honoured. See BUG-04.
* No algorithm controls are present in the window; the sidebar and histogram
  areas are placeholders because Member 3's files are empty.
* The viewer clear/render path had a real defect (deleted Tk image reused on the
  next render). QA fixed it minimally; see BUG-03 and section 6.

**Dependencies:** CustomTkinter, Pillow, `src.core.image_io`,
`src.core.pipeline`.

**Interfaces:** `DIPStudioApp`, `ImageViewer`, `apply_operation`,
`mount_control_panel`, `mount_histogram_panel`.

**Integration status:** shell and viewer integrated with pipeline and I/O;
algorithm controls are **not integrated** (Member 3 missing).

**Testable:** startup, open/save/reset/undo/redo, theme, zoom limits, rendering,
mount hooks, real mainloop startup. 15 GUI tests: 14 pass, 1 xfail (zoom).

**Status:** **PARTIALLY COMPLETE.** The shell and viewer lifecycle work; zoom
above 100% is defective (BUG-04). Algorithm controls belong to Member 3 and are
absent, so the GUI cannot run algorithms without programmatic calls.

---

### 4.3 Member 3 — Controls and histogram UI

**Responsibility:** tabbed parameter sidebar (Point, Histogram, Smoothing,
Sharpening, Noise), sliders/dropdowns/apply buttons, embedded live Matplotlib
before/after histograms.

**Implemented:** nothing. `src/gui/control_panel.py` and
`src/gui/histogram_panel.py` are 0-byte files. `DIPStudioApp` creates
placeholder labels reading “Member 3 controls mount here” and “Member 3
histograms mount here”.

**Missing:** every control, every tab, every slider, the histogram widget, and
the wiring from controls to `apply_operation`.

**Dependencies:** would depend on all algorithm modules and Matplotlib.

**Interfaces:** only the mount hooks in `DIPStudioApp` exist; no concrete
control/histogram widget exists.

**Integration status:** **BLOCKED** — algorithms cannot be invoked from the GUI.
This is the largest functional gap in the application.

**Testable:** only the placeholder existence and the mount hooks; no control
functionality can be tested because it does not exist.

**Status:** **NOT IMPLEMENTED / BLOCKED.**

---

### 4.4 Member 4 — Intensity transforms (`intensity.py`)

**Responsibility:** image negative, logarithmic transform, gamma correction,
piecewise-linear contrast stretching; grayscale and RGB support.

**Implemented (present on `origin/dev`, merged into `qa/module-10`):**
* `apply_to_luminance(image, transform, color_order="RGB")`: validates
  `np.ndarray`, `uint8`, non-empty, shape `(H,W)` or `(H,W,3)`, color order;
  applies transform to grayscale or the Y channel of YCrCb, converts back.
* `negative`: `s = 255 - r`.
* `log_transform`: `s = 255 / ln(256) * ln(1+r)` using `np.log1p`.
* `gamma_correction`: `s = 255 * (r/255)^gamma`; validates finite positive
  gamma and rejects booleans.
* `contrast_stretching`: three-segment piecewise-linear mapping with validated
  control points and safe handling of `r1=0` / `r2=255`.

**Missing / limitations:**
* RGB transforms operate on luminance only. For saturated colours the result is
  clipped to the RGB gamut, so the output luminance is not exactly the
  mathematical `255 - Y` (documented in `docs/math/`; BUG-06).
* Results are truncated (not rounded) when cast to `uint8`; error is at most one
  grey level (BUG-09).
* Not wired to any GUI control.

**Dependencies:** NumPy, OpenCV (YCrCb conversion only).

**Interfaces:** the five functions above; all accept/return `uint8` arrays of the
same shape and do not mutate inputs.

**Integration status:** implementation complete; **GUI integration absent**.
Can be used programmatically and through `DIPStudioApp.apply_operation`.

**Testable:** fully at function level; 48 tests plus independent math checks.

**Status:** **COMPLETE** implementation. GUI integration is BLOCKED by Member 3
and is not part of this module's status.

---

### 4.5 Member 5 — Slicing and thresholding (`slicing.py`)

**Responsibility:** intensity/grey-level slicing (binary and preserve modes),
bit-plane extraction/reconstruction, global thresholding, Otsu thresholding,
adaptive local-mean thresholding.

**Implemented (present on `origin/dev`, merged into `qa/module-10`):**
* `intensity_slice(image, lower, upper, mode="binary"|"preserve")` with inclusive
  bounds and a single BT.601 luminance decision per RGB pixel.
* `extract_bit_plane(image, plane)` for planes 0–7, scaled to 0/255.
* `reconstruct_from_planes(image, planes)` using an OR-ed bit mask; accepts
  iterables/generators, duplicates and unordered planes; empty set yields 0.
* `global_threshold(image, threshold)` with strict `>` comparison.
* `otsu_threshold(image)` using histogram, cumulative sums and between-class
  variance with a safe divide for empty classes.
* `adaptive_threshold(image, block_size=11, c=2.0)` using edge-replicated
  padding and a summed-area table for O(1) window means.
* Validation of image type/dtype/shape, bounds, plane indices, threshold,
  odd block size ≥ 3 and finite offset.

**Missing / limitations:**
* Empty images are not rejected consistently: `global_threshold` and
  `otsu_threshold` return an empty array, Otsu emits a divide warning, and
  `adaptive_threshold` raises an internal `np.pad` `ValueError`. See BUG-07.
* Otsu on a single-intensity image is mathematically undefined; the
  implementation returns all 0 for a uniform 0 image and all 255 for a uniform
  non-zero image. See BUG-08.
* Not wired to any GUI control.

**Dependencies:** NumPy only (no OpenCV in this module).

**Interfaces:** the six functions above; same-shape `uint8` in/out, no mutation.

**Integration status:** implementation complete; **GUI integration absent**.

**Testable:** fully; 80 tests plus independent brute-force/naive reference
checks.

**Status:** **COMPLETE** implementation. GUI integration is BLOCKED by Member 3
and is not part of this module's status.

---

### 4.6 Member 6 — Histogram processing (`histogram.py`)

**Responsibility (README):** histogram/CDF computation, global equalization,
histogram matching, CLAHE.

**Actual:** `src/algorithms/histogram.py` is a 0-byte file. No functions,
classes, constants or tests exist.

**Status:** **NOT IMPLEMENTED.** No interface can be tested; no mathematical
claims are made about it in `docs/math/`.

**Dependencies:** would depend on NumPy (and possibly OpenCV for colour
conversion, but the README requires from-scratch implementation).

**Integration status:** blocked by absence. The histogram GUI panel is also
empty, so there is no partial path.

---

### 4.7 Member 7 — Spatial smoothing (`smoothing.py`)

**Responsibility (README):** custom padding and convolution, box, Gaussian,
median, min/max filters.

**Actual:** 0-byte file. **NOT IMPLEMENTED.**

**Status:** **NOT IMPLEMENTED.**

**Dependencies:** NumPy. **Integration:** none. **Testable:** nothing.

---

### 4.8 Member 8 — Sharpening and edges (`sharpening.py`)

**Responsibility (README):** Laplacian sharpening, unsharp masking, high-boost,
Sobel/Prewitt.

**Actual:** 0-byte file. **NOT IMPLEMENTED.**

**Status:** **NOT IMPLEMENTED.**

**Dependencies:** NumPy. **Integration:** none. **Testable:** nothing.

---

### 4.9 Member 9 — Noise and adaptive denoising (`noise.py`)

**Responsibility (README):** salt-and-pepper, Gaussian and speckle noise;
adaptive median and bilateral filters.

**Actual:** 0-byte file. **NOT IMPLEMENTED.**

**Status:** **NOT IMPLEMENTED.**

**Dependencies:** NumPy. **Integration:** none. **Testable:** nothing.

---

### 4.10 Member 10 — QA, math docs and demo

**Responsibility:** tests for implemented algorithms, module audit, mathematical
verification, demo, bug reports.

**Delivered:**
* `tests/` suite: 204 collected tests across unit, integration, system, edge
  case and independent mathematical verification.
* `docs/qa/`: this report, test plan, test cases, test results, integration
  report, bug report, final report, raw pytest output and JUnit XML.
* `docs/math/`: formula reference, mathematical verification, worked examples,
  and index; the existing `docs/math_formulas.md` (Member 5) is preserved.
* `docs/demo/`: executable demo, scenarios, generated inputs/outputs and a
  reproducible README.
* One minimal GUI defect fix (viewer clear/render) with a regression test.
* Test-infrastructure fixes (stable single Tk interpreter, delayed-callback
  cancellation).

**Status:** **COMPLETE** for the implemented scope; explicitly limited by the
unimplemented modules.

---

## 5. README claims vs. verified reality

| README claim | Verified reality |
|---|---|
| All six algorithm modules exist under `src/algorithms/` | Only `intensity.py` and `slicing.py` contain code; four files are 0 bytes. |
| GUI has tabbed controls and live histograms | `control_panel.py` and `histogram_panel.py` are 0 bytes; only placeholders exist. |
| `tests/test_algorithms.py` verifies every module | The file was 0 bytes on both branches; QA added a split suite. |
| `docs/math_formulas.md` documents all formulas | On `main` it was 0 bytes; `origin/dev` added slicing formulas only. QA added intensity/core math docs. |
| Pipeline, undo/redo, image I/O are integrated | Verified by tests; works for 8-bit images. |
| Main window/viewer work | Verified by GUI/system tests; viewer clear bug found and fixed; zoom >100% still broken. |

---

## 6. Changes made by QA (scope control)

1. **Created `qa/module-10`** from `main` and merged `origin/dev` to test the real
   implemented algorithms with the real GUI. `main` and `origin/dev` were not
   modified or force-pushed.
2. **Added the test suite** under `tests/` (new files; original
   `test_algorithms.py` converted from an empty stub to an index docstring).
3. **Fixed one small GUI defect** in `src/gui/image_viewer.py`: the viewer
   released a `CTkImage` before detaching it from the underlying Tk label, so a
   second render after `clear()` raised `TclError: image "pyimage1" doesn't
   exist`. The fix clears the underlying label image first and keeps the old
   `CTkImage` alive until the label has switched. Public interfaces are
   unchanged. A regression test was added.
4. **Fixed test infrastructure**, not application architecture: one stable Tk
   interpreter per test session and cancellation of delayed CustomTkinter
   callbacks before teardown.
5. **Added documentation and demo**; no algorithm code from other members was
   rewritten.

No refactoring of other members' algorithms was performed.

---

## 7. What can realistically be tested now

**Yes:**
* All functions in `intensity.py` and `slicing.py`.
* Pipeline load/apply/undo/redo/reset and its dtype/shape contract.
* Image I/O roundtrips for 8-bit PNG grayscale/RGB, RGB↔BGR conversion, RGBA
  alpha dropping, CTkImage scaling.
* GUI startup, open/save/reset/undo/redo, theme, viewer rendering, zoom limits,
  mount hooks, real mainloop start/stop.
* Cross-module paths: I/O → pipeline → intensity/slicing → save → reload.
* Mathematical correctness via independent brute-force and naive reference
  implementations.

**No (blocked by missing implementation):**
* Histogram equalization/matching/CLAHE.
* Box/Gaussian/median/min/max smoothing.
* Laplacian/unsharp/high-boost/Sobel/Prewitt sharpening.
* Noise generation, adaptive median, bilateral filtering.
* Any GUI control panel or live histogram interaction.
* A complete end-to-end GUI demo that applies algorithms from sliders.

These are documented as BLOCKED / NOT IMPLEMENTED, not as passing features.
