# Module 10 — Final Report (QA Testing, Math Docs & Demo)

**Project:** Spatial Domain Image Enhancement Studio  
**Module:** 10 — QA Testing, Math Docs & Demo  
**Date:** 2026-12-06  
**Branch:** `qa/module-10` (integration branch created by QA)  
**Base commit:** `e4b6760` (`Merge remote-tracking branch 'origin/dev' into qa/module-10`)  
**Working tree:** QA test, documentation and demo changes are uncommitted at the
time of this report; `main` and `origin/dev` were not modified.

---

## 1. Executive summary

Module 10 audited the whole repository, executed the implemented functionality,
verified the mathematics independently, and produced a reproducible demo and the
required documentation.

**Final verified result on `qa/module-10`:**

```text
204 tests collected
203 passed
1 xfailed (known viewer zoom defect)
0 failed
0 errors
0 skipped
```

The project is **not** complete as described by the README. Two algorithm
modules (`intensity.py`, `slicing.py`), the core pipeline, image I/O and the GUI
shell are implemented and tested. Four algorithm modules (`histogram.py`,
`smoothing.py`, `sharpening.py`, `noise.py`) and the two GUI panels
(`control_panel.py`, `histogram_panel.py`) are **0-byte files** and are reported
as NOT IMPLEMENTED / BLOCKED, not as working features.

The branch situation was material to the audit:

* `main` contained the core and GUI shell but **no algorithm implementations**.
* `origin/dev` contained real `intensity.py` and `slicing.py` plus slicing math
  documentation, but not the Member 2 GUI work.
* QA created `qa/module-10` from `main` and merged `origin/dev` so that the real
  algorithms and the real GUI could be tested together. Nothing was discarded
  and neither source branch was rewritten.

---

## 2. Deliverables

### 2.1 QA documentation

| File | Purpose |
|---|---|
| `docs/qa/module-status-report.md` | Full audit of all 10 members/modules, README claims vs. reality, scope changes |
| `docs/qa/test-plan.md` | Scope, strategy, environment, traceability, risks |
| `docs/qa/test-cases.md` | All 204 test cases grouped by area |
| `docs/qa/test-results.md` | Executed results, manual probes, infrastructure issues |
| `docs/qa/integration-report.md` | Implemented integration map and blocked paths |
| `docs/qa/bug-report.md` | 12 findings with reproduction, severity and status |
| `docs/qa/module-10-final-report.md` | This report |
| `docs/qa/pytest-output.txt` | Raw final pytest console output |
| `docs/qa/test-results.xml` | JUnit XML from the final run |
| `docs/qa/pytest-collected.txt` | All 204 collected node IDs |

### 2.2 Mathematical documentation

| File | Purpose |
|---|---|
| `docs/math/README.md` | Index and scope of mathematical documentation |
| `docs/math/formulas.md` | Consolidated formulas for implemented operations and core contracts |
| `docs/math/mathematical-verification.md` | Independent verification method, accuracy, complexity, limitations |
| `docs/math/examples.md` | Worked examples with actual program output |
| `docs/math/verification-run.txt` | Raw output of an independent recomputation of the documented examples |
| `docs/math_formulas.md` | Existing Member 5 slicing reference, preserved |
| `docs/task5_slicing.md` | Existing Member 5 developer guide, preserved |

### 2.3 Demo

| File | Purpose |
|---|---|
| `docs/demo/README.md` | Clean-environment setup, run instructions, scope and troubleshooting |
| `docs/demo/demo-scenarios.md` | Six scenarios with actual outputs and statuses |
| `docs/demo/demo.py` | Executable demo (deterministic inputs, real algorithms, real pipeline) |
| `docs/demo/examples/inputs/` | Deterministic PNG inputs |
| `docs/demo/examples/outputs/` | 33 generated PNG outputs |
| `docs/demo/examples/demo-output.txt` | Exact report written by the demo |
| `docs/demo/examples/demo-console.txt` | Console capture of the executed demo |

### 2.4 Tests

| File | Cases | Area |
|---|---:|---|
| `tests/test_intensity.py` | 48 | Member 4 intensity transforms |
| `tests/test_slicing.py` | 80 | Member 5 slicing/bit planes/thresholds |
| `tests/test_pipeline.py` | 19 | Member 1 pipeline/undo/redo |
| `tests/test_image_io.py` | 13 | Member 1 image I/O/CTk conversion |
| `tests/test_gui.py` | 15 | Member 2 GUI shell/viewer |
| `tests/test_integration.py` | 9 | Cross-module and system paths |
| `tests/test_math_verification.py` | 20 | Independent mathematical checks |
| `tests/test_algorithms.py` | 0 (index) | Entry-point docstring pointing to the split suite |
| **Total** | **204** | |

Supporting files: `tests/conftest.py` (fixtures, session GUI app, state reset),
`tests/reference_impl.py` (independent BT.601, brute-force Otsu, naive adaptive
threshold, piecewise stretch).

---

## 3. Execution evidence

### 3.1 Automated tests

Command:

```bash
python -m pytest -q -rxX --junitxml=docs/qa/test-results.xml
```

Actual final output:

```text
..............x......................................................... [ 35%]
........................................................................ [ 70%]
............................................................             [100%]
=========================== short test summary info ===========================
XFAIL tests/test_gui.py::test_viewer_zoom_above_100_percent_enlarges_image
  - Known defect (Member 2): to_ctk_image caps scale at 1.0, so viewer zoom
    above 100% cannot enlarge the image even though MAX_ZOOM=4.0.
203 passed, 1 xfailed in 2.48s
```

Duration varies slightly between runs (2.48–2.98 s in this environment); the
counts were identical on every confirmation run.

Collection:

```text
204 tests collected in 0.26s
```

Per-file results:

| File | Cases | Passed | Xfailed | Failed |
|---|---:|---:|---:|---:|
| `test_intensity.py` | 48 | 48 | 0 | 0 |
| `test_slicing.py` | 80 | 80 | 0 | 0 |
| `test_pipeline.py` | 19 | 19 | 0 | 0 |
| `test_image_io.py` | 13 | 13 | 0 | 0 |
| `test_gui.py` | 15 | 14 | 1 | 0 |
| `test_integration.py` | 9 | 9 | 0 | 0 |
| `test_math_verification.py` | 20 | 20 | 0 | 0 |
| **Total** | **204** | **203** | **1** | **0** |

> **JUnit encoding note:** `docs/qa/test-results.xml` reports the single xfail
> as `skipped="1"`. This is pytest's standard JUnit representation of an expected
> failure, not a skipped test; the console summary reports 0 actual skips.

### 3.2 Environment

| Item | Value |
|---|---|
| OS | Windows (win32) |
| Python | 3.13.5 |
| NumPy | 2.5.5 |
| OpenCV | 5.1.0 |
| Pillow | 12.3.0 |
| CustomTkinter | 6.0.0 |
| Matplotlib | 3.11.2 (installed; not exercised by implemented features) |
| pytest | 9.1.1 |
| Tk | 8.6 (real display; GUI tests executed, none skipped) |

The declared `requirements.txt` was used; no new runtime dependency was added
for testing.

### 3.3 Demo execution

Command:

```bash
python docs/demo/demo.py
```

The demo generated:

* 3 deterministic inputs (`gray.png`, `rgb.png`, `bimodal.png`);
* 33 output files (processed images and side-by-side comparisons);
* `demo-output.txt` with the exact console report.

Actual key output:

```text
negative             = [[255, 191, 127, 63, 0]]
log                  = [[0, 191, 223, 242, 255]]
gamma(0.5)           = [[0, 127, 180, 221, 255]]
gamma(2.0)           = [[0, 16, 64, 144, 255]]

bits (k=0..7)        = [1, 0, 1, 0, 1, 1, 0, 1]
reconstruct [7,5]    = 160
reconstruct all      = 181

reset: history=[] equals_original=True
exact roundtrip: True
```

### 3.4 Reproducibility check

The demo was executed twice. All 33 output files had identical SHA-256 hashes on
both runs, and `demo-output.txt` was byte-identical:

```text
REPRODUCIBLE: all output hashes identical across two runs (33 files)
REPRODUCIBLE: demo-output.txt identical across runs
```

No random seed, network access or external dataset is used.

### 3.5 Independent recomputation of the worked examples

A separate script recomputed the documented examples directly from the
textbook formulas (not by calling the implementation) and compared them with the
real function output:

```text
negative actual  : [[255, 191, 127, 63, 0]]
log actual       : [[0, 191, 223, 242, 255]]
gamma(0.5) actual: [[0, 127, 180, 221, 255]]
gamma(2.0) actual: [[0, 16, 64, 144, 255]]
contrast actual  : [[0, 15, 30, 31, 125, 220, 220, 255]]
181 bits k=0..7  : [1, 0, 1, 0, 1, 1, 0, 1]
Otsu brute-force T: 10
adaptive actual == naive: True
ALL DOCUMENTED MATH EXAMPLES INDEPENDENTLY VERIFIED
```

Raw output: `docs/math/verification-run.txt`.

---

## 4. Module status

| # | Module | Status | Evidence |
|---|---|---|---|
| 1 | Core pipeline + image I/O | **COMPLETE** (8-bit path) | 19 pipeline + 13 I/O tests pass; 16-bit limitation documented |
| 2 | Main window + viewer | **PARTIALLY COMPLETE** | 15 GUI tests: 14 pass, 1 xfail (zoom >100%) |
| 3 | Controls + histogram UI | **NOT IMPLEMENTED / BLOCKED** | Both files are 0 bytes; placeholders only |
| 4 | Intensity transforms | **COMPLETE implementation**, not GUI-wired | 48 tests + math verification pass |
| 5 | Slicing / thresholding | **COMPLETE implementation**, not GUI-wired | 80 tests + brute-force/naive checks pass |
| 6 | Histogram processing | **NOT IMPLEMENTED** | `histogram.py` is 0 bytes |
| 7 | Spatial smoothing | **NOT IMPLEMENTED** | `smoothing.py` is 0 bytes |
| 8 | Sharpening + edges | **NOT IMPLEMENTED** | `sharpening.py` is 0 bytes |
| 9 | Noise + denoising | **NOT IMPLEMENTED** | `noise.py` is 0 bytes |
| 10 | QA, math docs, demo | **COMPLETE for implemented scope** | This report + test suite + demo |

“COMPLETE implementation” for Members 4–5 means the algorithm functions are
correct and tested. It does **not** mean they are reachable from GUI controls:
Member 3's panels are missing, so the GUI cannot invoke them without code.

---

## 5. Bugs and limitations

### 5.1 Fixed by QA

| ID | Severity | Defect | Fix |
|---|---|---|---|
| BUG-03 | Medium | Viewer raised `TclError: image "pyimageN" doesn't exist` on the second render after `clear()` | Clear the underlying Tk label image before releasing the `CTkImage`; keep the old image alive until the label switches. Regression test added. |
| BUG-12 | Info | Original `tests/test_algorithms.py` was 0 bytes while README claimed a full suite | Replaced with an index docstring; added the split 204-case suite. |

The viewer fix is the only application-code change made by QA. It is minimal,
preserves public interfaces, and is covered by
`test_viewer_can_render_clear_and_render_again`.

### 5.2 Open defects / limitations

| ID | Severity | Area | Summary |
|---|---|---|---|
| BUG-01 | High | Member 3 | Control/histogram panels are empty; no GUI algorithm workflow or live histograms |
| BUG-02 | High | Process | `main` lacks implemented algorithms while README describes them as complete; QA added a status banner but the branch merge is still a team decision |
| BUG-04 | Medium | Member 2 | Zoom >100% changes the label but cannot enlarge the image (`to_ctk_image` caps scale at 1.0); strict xfail |
| BUG-05 | Medium | Member 1 | 16-bit input is truncated modulo 256 instead of scaled or rejected |
| BUG-06 | Medium | Member 4 | RGB intensity transforms are luminance-only; saturated colours are gamut-clipped, so `Y_out ≠ 255 - Y_in` |
| BUG-07 | Low | Member 5 | Empty-image handling is inconsistent (global/Otsu return empty; Otsu warns; adaptive raises) |
| BUG-08 | Low | Member 5 | Otsu is undefined for a uniform single-class image; returns all 0 or all 255 depending on value |
| BUG-09 | Low | Member 4 | Float results are truncated, not rounded, when cast to `uint8` (≤1 grey level) |
| BUG-10 | Low | Member 1 | `get_image_info` labels any non-1-channel 3-D array as RGB, including 2-channel |
| BUG-11 | Low | Member 1 | `save_image` has no explicit 4-channel handling |

Full reproduction steps and suggested fixes are in
`docs/qa/bug-report.md`.

### 5.3 Unverified / untestable areas

No tests or mathematical claims are made for:

* histogram equalization, matching, CLAHE;
* box, Gaussian, median, min/max smoothing;
* Laplacian, unsharp masking, high-boost, Sobel/Prewitt;
* salt-and-pepper, Gaussian, speckle noise, adaptive median, bilateral;
* GUI sliders/tabs/Apply buttons and live before/after histograms;
* a complete end-to-end GUI algorithm workflow.

These are missing implementations, not passing features.

---

## 6. Mathematical verification

The verification used independent references, not a re-run of the production
code:

* textbook formulas evaluated in `float64` for negative, log, gamma, contrast
  stretching, slicing and thresholds;
* exhaustive checks over all 256 `uint8` values for point formulas and bit
  planes;
* brute-force Otsu over all 256 candidate thresholds;
* naive per-pixel local-mean loops with edge-replicated padding for adaptive
  thresholding;
* fixed-seed random images for Otsu and adaptive thresholding.

**Result:** all implemented formulas matched their references within the
documented one-grey-level quantisation (truncation), and the bit-plane, Otsu and
adaptive implementations matched the independent references exactly.

Key limitations established mathematically:

1. **RGB negative is luminance-only.** Neutral pixels invert exactly within
   rounding, but saturated colours are clipped by the RGB gamut. Example:
   `(255,0,0)` has `Y=76.245` and becomes `(255,103,103)` with `Y=148.448`, so
   `Y_out ≠ 178.755`. This follows from README Rule 4, not from an arithmetic
   error.
2. **Otsu needs two classes.** For a uniform image all between-class variances
   are zero; the implementation deterministically returns threshold 0, which is
   not mathematically meaningful.
3. **Quantisation truncates.** `np.clip(...).astype(np.uint8)` floors positive
   floats; ideal values such as `127.5` become `127`. Tests allow one grey level
   where appropriate.
4. **16-bit input is not safe.** The loader wraps values modulo 256; this is a
   data-loss defect, not a verified mathematical path.

Details and worked examples: `docs/math/mathematical-verification.md`,
`docs/math/examples.md`.

---

## 7. Changes made by QA (scope control)

1. **Created `qa/module-10`** from `main` and merged `origin/dev` to test the real
   algorithms with the real GUI. `main` and `origin/dev` were not modified.
2. **Added the pytest suite** under `tests/`; the original empty
   `test_algorithms.py` became an index docstring.
3. **Fixed one small GUI defect** in `src/gui/image_viewer.py` (Tk image
   lifecycle after `clear()`), with a regression test.
4. **Stabilised test infrastructure:** one session-wide real Tk app with
   per-test state reset; delayed `after` callbacks cancelled before teardown;
   the mainloop system test uses the guaranteed display fixture instead of
   probing Tk twice.
5. **Added QA/math/demo documentation** and the executable demo.
6. **Added a status banner to `README.md`** so the repository no longer presents
   unimplemented modules as complete.

No algorithm from another member was rewritten or refactored. The only
application-code edit is the minimal viewer lifecycle fix.

---

## 8. Honest assessment

### What works

* Grayscale and RGB intensity transforms (with the documented RGB limitation).
* Intensity slicing, bit-plane extraction/reconstruction, global, Otsu and
  adaptive thresholding.
* Pipeline apply/undo/redo/reset with shape/dtype contracts and copy semantics.
* 8-bit PNG grayscale/RGB load/save, BGR↔RGB conversion, RGBA alpha dropping,
  CTkImage downscaling.
* GUI shell: startup, open/save/reset/undo/redo, theme, viewer render/clear,
  zoom controls (with the >100% defect), mount hooks.
* Real application mainloop startup and clean shutdown.

### What does not work / does not exist

* No GUI controls or live histograms; algorithms cannot be applied from the
  window.
* No histogram processing, smoothing, sharpening or noise/denoising modules.
* No end-to-end GUI workflow that exercises the implemented algorithms through
  sliders.
* Zoom above 100% does not enlarge the image.
* 16-bit images are silently corrupted by the loader.

### Is Module 10 complete?

**Yes, for the implemented scope.** The audit, tests, mathematical verification,
bug report, demo and documentation are complete and reproducible. The project as
a whole is **not** complete, and this report does not claim otherwise.

---

## 9. Recommendations

1. **Merge `origin/dev` into `main`** after review, or keep the README status
   banner until the merge happens.
2. **Implement Member 3's control/histogram panels** next; they are the largest
   functional gap and block every GUI algorithm workflow.
3. **Fix BUG-04** with an explicit `allow_upscale` policy in `to_ctk_image` or
   the viewer; keep the strict xfail until then.
4. **Decide the 16-bit policy** in `load_image` (scale or reject) and add a test.
5. **Document or change RGB negative semantics**; consider a per-channel
   negative option if a photographic complement is intended.
6. **Add empty-image validation** to `slicing._validate_image` (one line).
7. **Use `np.rint`** if exact rounding is desired; otherwise keep the documented
   truncation.
8. **Implement Modules 6–9** and add tests/math docs for them before claiming the
   README feature set is complete.

---

## 10. Final checklist

| Requirement | Status | Evidence |
|---|---|---|
| Audit all modules | DONE | `docs/qa/module-status-report.md` |
| Classify every module honestly | DONE | Status table in §4; 0-byte evidence |
| Execute real tests | DONE | 204 collected, 203 passed, 1 xfailed, 0 skipped |
| Verify algorithms mathematically | DONE | `docs/math/mathematical-verification.md`, 20 math tests |
| Provide worked examples with real output | DONE | `docs/math/examples.md`, `docs/demo/examples/demo-output.txt` |
| Provide reproducible demo | DONE | `docs/demo/demo.py`; identical hashes across two runs |
| Document bugs and limitations | DONE | `docs/qa/bug-report.md`; §5 |
| Fix only QA-related small defects | DONE | One viewer lifecycle fix + test infrastructure + docs |
| Avoid pretending unfinished modules are complete | DONE | NOT IMPLEMENTED/BLOCKED statuses; README banner |
| Final report | DONE | This document |

**Conclusion:** Module 10 deliverables are complete and evidence-backed. The
repository contains a working, tested subset of the intended DIP studio; the
missing modules and GUI controls are explicitly documented and are not presented
as working features.
