# Module 10 — Final Report

**Project:** Spatial Domain Image Enhancement Studio
**Module:** 10 — QA Testing, Mathematical Documentation & Demonstration
**Date:** 2026-12-12
**Branch:** `feat/member10-qa`
**Working tree:** current repository state; all six algorithm modules and both
GUI panels are implemented. This report describes that state, not `main` or the
older 2026-12-06 snapshot.

---

## Executive summary

Module 10 verified the repository as it exists now, extended the automated suite
to cover every implemented algorithm, documented the mathematics independently,
and produced a deterministic executable demo.

**Final automated result:**

```text
826 collected
824 passed
2 xfailed (documented known defects: BUG-04, BUG-13)
0 failed
0 errors
0 skipped
```

**Final demo result:**

```text
67 output PNG files
all 67 byte-identical across two runs (SHA-256)
demo-output.txt byte-identical across runs
```

The audit found **no unimplemented module** in the working tree. It did find and
document three new defects (BUG-13, BUG-14, BUG-15) and confirmed that five
older reports (BUG-01, BUG-02, BUG-03, BUG-07, BUG-12) are resolved or stale in
this tree. No source file outside the authorized scope was modified by this
task.

---

## A. Tests completed

### A.1 Suite composition

The suite is split by module and runs headless-safe except for the real-Tk GUI
tests, which executed because a display was available.

| Test file | Cases | Functions | Passed | Xfailed | Area |
|---|---:|---:|---:|---:|---|
| `tests/test_intensity.py` | 60 | 31 | 60 | 0 | Intensity transforms |
| `tests/test_slicing.py` | 248 | 51 | 248 | 0 | Slicing, bit planes, thresholds |
| `tests/test_histogram.py` | 60 | 30 | 59 | 1 | Equalization, matching, CLAHE |
| `tests/test_smoothing.py` | 200 | 33 | 200 | 0 | Box/Gaussian/median/min/max |
| `tests/test_sharpening.py` | 136 | 28 | 136 | 0 | Laplacian/unsharp/high-boost/Sobel/Prewitt |
| `tests/test_noise.py` | 22 | 22 | 22 | 0 | Noise generators and bilateral |
| `tests/test_pipeline.py` | 19 | 19 | 19 | 0 | Pipeline/undo/redo/reset |
| `tests/test_image_io.py` | 13 | 13 | 13 | 0 | 8-bit I/O and CTk scaling |
| `tests/test_gui.py` | 15 | 15 | 14 | 1 | GUI shell and viewer |
| `tests/test_gui_panels.py` | 10 | 10 | 10 | 0 | Control and histogram panels |
| `tests/test_integration.py` | 11 | 11 | 11 | 0 | Cross-module and system paths |
| `tests/test_math_verification.py` | 32 | 18 | 32 | 0 | Independent math checks |
| **Total** | **826** | **281** | **824** | **2** | |

`tests/test_algorithms.py` is an index docstring pointing to the split suite.
`tests/reference_impl.py` holds independent loop/textbook references; it is not
imported by the application. `tests/conftest.py` provides the session GUI app,
per-test state reset and display fixtures.

### A.2 Coverage matrix — every implemented public function

Statuses: **PASSED** = explicitly exercised and executed; **XFAIL** = exercised,
fails for a documented defect, strict expected failure; **NOT TESTED** = no
claim made and the reason is stated. No unexecuted case is counted as passed.

| Module | Public function | Explicit coverage | Status |
|---|---|---|---|
| `intensity` | `apply_to_luminance` | custom grayscale/RGB transforms | PASSED |
| `intensity` | `is_valid_number` | numeric/bool/NaN/string matrix | PASSED |
| `intensity` | `negative` | exact, involution, RGB, exhaustive | PASSED |
| `intensity` | `log_transform` | formula, endpoints, monotonicity, exhaustive | PASSED |
| `intensity` | `gamma_correction` | γ=0.25/0.5/1/2/3, endpoints, validation, exhaustive | PASSED |
| `intensity` | `contrast_stretching` | piecewise formula, continuity, degeneracy, validation | PASSED |
| `slicing` | `intensity_slice` | binary/preserve, bounds, RGB, immutability | PASSED |
| `slicing` | `extract_bit_plane` | 8 planes, RGB, exhaustive 0..255 | PASSED |
| `slicing` | `reconstruct_from_planes` | subsets, full identity, empty set, validation | PASSED |
| `slicing` | `global_threshold` | strict `>`, boundaries, RGB, validation | PASSED |
| `slicing` | `otsu_threshold` | bimodal, brute-force, random, uniform fallback | PASSED |
| `slicing` | `adaptive_threshold` | naive reference, offsets, block sizes, RGB | PASSED |
| `histogram` | `compute_histogram` | counts, CDF, RGB rounding, validation | PASSED |
| `histogram` | `histogram_equalization` | CDF-min LUT, ramp, constant, random reference | PASSED |
| `histogram` | `histogram_matching` | ramp/bimodal/random loop reference, validation | PASSED |
| `histogram` | `clahe` | one-tile identity, grids, shapes, validation; constant-image case is a defect | **XFAIL** (BUG-13) |
| `smoothing` | `pad_image` | reflect/zero, RGB axes, validation, float-size defect recorded | PASSED |
| `smoothing` | `get_windows` | shape and contents | PASSED |
| `smoothing` | `convert_result` | clip and round | PASSED |
| `smoothing` | `box_filter` | loop reference 3/5/7 × padding, corner cases | PASSED |
| `smoothing` | `gaussian_filter` | loop reference, binomial kernels, centres | PASSED |
| `smoothing` | `median_filter` | loop reference, impulse removal | PASSED |
| `smoothing` | `min_filter` | loop reference, bounds | PASSED |
| `smoothing` | `max_filter` | loop reference, bounds | PASSED |
| `sharpening` | `laplacian_sharpening` | 4/8 connectivity, λ, constant identity | PASSED |
| `sharpening` | `unsharp_masking` | loop reference, amount, ±1 constant case | PASSED |
| `sharpening` | `high_boost_filtering` | loop reference, boost, A=1 | PASSED |
| `sharpening` | `sobel_sharpening` | loop gradient reference, edge response | PASSED |
| `sharpening` | `prewitt_sharpening` | loop gradient reference, edge response | PASSED |
| `noise` | `add_salt_pepper_noise` | exact RNG sequence, amount 0/1, RGB, statistics | PASSED |
| `noise` | `add_gaussian_noise` | exact seeded output, statistics, clipping | PASSED |
| `noise` | `add_speckle_noise` | exact seeded output, zero image, intensity scaling | PASSED |
| `noise` | `bilateral_filter` | constant identity, edge preservation, denoising | PASSED |
| `pipeline` | `load/apply/undo/redo/reset` | state machine, copy semantics, error paths | PASSED |
| `image_io` | `load_image/save_image/to_ctk_image/get_image_info` | roundtrip, BGR/RGB, alpha, metadata, scaling | PASSED |
| GUI | `DIPStudioApp`, `ImageViewer`, `ControlPanel`, `HistogramPanel` | startup, open/save, undo/redo, tabs, live histograms | PASSED except zoom >100% (**XFAIL**, BUG-04) |

**Not tested as supported features (explicitly excluded, reason given):**

| Item | Reason |
|---|---|
| 16-bit image fidelity | Loader truncates modulo 256; 8-bit is the project contract (BUG-05) |
| Exact photographic RGB complement | Luminance-only path clips saturated colours (BUG-06) |
| Exact OpenCV bilateral arrays | Numerics are implementation-defined; property tests used |
| 4-channel `save_image` | No explicit RGBA path (BUG-11) |

### A.3 The two expected failures

1. `tests/test_gui.py::test_viewer_zoom_above_100_percent_enlarges_image`
   — **BUG-04**. `to_ctk_image` caps scale at `1.0`, so the viewer label zooms
   but the image does not enlarge.
2. `tests/test_histogram.py::test_clahe_constant_image_is_unchanged`
   — **BUG-13**. CLAHE clip redistribution maps a constant tile to an extreme
   value instead of leaving it unchanged.

Both use `xfail(strict=True)`, so a silent fix becomes an XPASS and forces the
test/doc update. The JUnit XML reports them as `skipped="2"`; that is pytest’s
standard encoding for xfail, not two skipped tests. Console and per-file counts
show 0 actual skips.

### A.4 Commands and raw evidence

```bash
python -m pytest -q -rxX
python -m pytest -q -rxX --junitxml=docs/qa/test-results.xml
python -m pytest --collect-only -q
python docs/demo/demo.py
```

| Evidence | File |
|---|---|
| Final console output | `docs/qa/pytest-output.txt` |
| JUnit XML (826 tests, 0 failures) | `docs/qa/test-results.xml` |
| All 826 collected node IDs | `docs/qa/pytest-collected.txt` |
| Per-case catalogue | `docs/qa/test-cases.md` |
| Results and probes | `docs/qa/test-results.md` |

---

## B. Documentation completed

### B.1 QA documents

| Document | Contents |
|---|---|
| `docs/qa/module-status-report.md` | Module-by-module status with final counts and limitations |
| `docs/qa/test-plan.md` | Scope, strategy, traceability, risks, 826-case plan |
| `docs/qa/test-cases.md` | All 281 test functions with per-function case counts and statuses |
| `docs/qa/test-results.md` | Final 826/824/2 result, per-file table, xfails, manual probes, environment |
| `docs/qa/integration-report.md` | Integration map, tested paths, contracts, partial/defect paths |
| `docs/qa/bug-report.md` | BUG-01…BUG-15 with reproduction, severity and status |
| `docs/qa/module-10-final-report.md` | This report |

### B.2 Mathematical documents

| Document | Contents |
|---|---|
| `docs/math/README.md` | Index, scope, conventions, reproduction commands |
| `docs/math/formulas.md` | Formulas for all 21 sections: intensity, slicing, bit planes, thresholds, histogram family, smoothing, sharpening, noise, pipeline, I/O, complexity |
| `docs/math/mathematical-verification.md` | 42-property verification matrix, quantisation analysis, accuracy, assumptions, complexity, limitations |
| `docs/math/examples.md` | 23 worked examples with actual program output |
| `docs/math/verification-run.txt` | Raw independent recomputation ending in `ALL DOCUMENTED MATH EXAMPLES INDEPENDENTLY VERIFIED` |

`docs/math_formulas.md` (Member 5’s slicing reference) was **not modified**; the
new documentation is consistent with it and points to it as the authoritative
slicing source. `docs/task5_slicing.md` was also left untouched.

### B.3 Demo documents

| Document | Contents |
|---|---|
| `docs/demo/README.md` | Setup, run instructions, generated files, GUI walkthrough, troubleshooting, honest scope |
| `docs/demo/demo-scenarios.md` | Nine scenarios with actual values, statistics, images and statuses |
| `docs/demo/demo.py` | Deterministic executable demo covering all implemented families |
| `docs/demo/examples/demo-output.txt` | Exact report written by the script |
| `docs/demo/examples/demo-console.txt` | Byte-identical console capture |

The demo covers intensity, RGB luminance behaviour, slicing, bit planes,
global/Otsu/adaptive thresholds, histogram analysis/equalization/matching/CLAHE,
five smoothing filters, five sharpening operators, three noise generators,
bilateral denoising, a seven-step cross-module pipeline with undo/redo/reset, and
a real PNG roundtrip.

### B.4 Verification method

Correctness was established with independent references, not by re-running the
implementation:

* textbook formulas evaluated in `float64`/`float32`;
* exhaustive enumeration of all 256 `uint8` values for point formulas and bit
  planes;
* loop-based CDF-min equalization and CDF matching;
* brute-force Otsu over all 256 thresholds;
* naive per-pixel local-mean loops with edge padding;
* explicit loop convolution and order-statistic windows;
* exact reconstruction of the RNG call sequence for seeded noise;
* property checks for OpenCV’s bilateral filter.

The raw run reports `max |actual − expected|` per check and only prints success
if every check passes. Integer/bitwise paths match exactly; float paths match
within at most one grey level under the documented quantisation.

---

## C. Bugs discovered and bug status

### C.1 New defects found in this audit

| ID | Severity | Module | Summary | Status |
|---|---|---|---|---|
| BUG-13 | Medium | Member 6 — histogram | CLAHE maps a constant image/region to an extreme value (e.g. constant 42 → 255) because clip redistribution spreads a single occupied bin across all bins | OPEN; strict xfail |
| BUG-14 | Low | Member 8 — sharpening | Unsharp masking can lose one grey level on a constant image (e.g. 77 → 76) due to float32 truncation | OPEN |
| BUG-15 | Low | Member 7 — smoothing | A float `kernel_size` such as `3.0` passes membership validation and reaches `np.pad`, raising a raw `TypeError` instead of the documented `ValueError` | OPEN |

Reproductions:

```python
# BUG-13
import numpy as np
from src.algorithms import histogram
print(np.unique(histogram.clahe(np.full((16, 16), 42, np.uint8),
                                clip_limit=2.0, tile_grid_size=(8, 8))))  # [255]

# BUG-14
from src.algorithms import sharpening
print(np.unique(sharpening.unsharp_masking(np.full((7, 9), 77, np.uint8))))  # [76]

# BUG-15
from src.algorithms import smoothing
smoothing.gaussian_filter(np.zeros((5, 5), np.uint8), kernel_size=3.0)
# TypeError: pad_width must be of integral type
```

### C.2 Older reports: resolved or stale in this tree

| ID | Old claim | Current verified state |
|---|---|---|
| BUG-01 | Control/histogram panels were 0 bytes | **RESOLVED**: both implemented, mounted, 10 panel tests pass |
| BUG-02 | `main` lacked algorithm modules | **RESOLVED for this working tree**: all six modules present and exercised; merge is a team process decision |
| BUG-03 | Viewer crashed after `clear()` | **FIXED** (already in tree): regression test passes three render/clear cycles |
| BUG-07 | Empty-image handling inconsistent in slicing | **RESOLVED**: every public slicing function raises `ValueError("image cannot be empty")` |
| BUG-12 | `tests/test_algorithms.py` was empty | **RESOLVED**: now an index; real suite is 826 cases / 281 functions |

### C.3 Still-open design limitations

| ID | Severity | Module | Summary |
|---|---|---|---|
| BUG-04 | Medium | Viewer / image I/O | Zoom above 100% cannot enlarge the image; strict xfail |
| BUG-05 | Medium | Image I/O | 16-bit input is truncated modulo 256 instead of scaled or rejected |
| BUG-06 | Medium | Intensity | RGB transforms are luminance-only; saturated colours are gamut-clipped, so `Y_out ≠ 255 − Y_in` |
| BUG-08 | Low | Slicing | Otsu is undefined for a uniform image; deterministic fallback can return all white |
| BUG-09 | Low | Intensity/sharpening | Float results truncate rather than round when cast to `uint8` (≤1 grey level) |
| BUG-10 | Low | Image I/O | `get_image_info` labels any non-1-channel 3-D array as RGB, including 2-channel |
| BUG-11 | Low | Image I/O | `save_image` has no explicit 4-channel RGBA handling |

Full reproduction steps and suggested fixes are in `docs/qa/bug-report.md`.
None of these was fixed in another member’s source by this audit.

---

## D. Exact file change list

Only files under `tests/`, `docs/qa/`, `docs/math/` and `docs/demo/` were
changed by Module 10. `src/`, `main.py`, `requirements.txt`, `pyproject.toml`,
`README.md`, `.gitignore`, `docs/math_formulas.md` and `docs/task5_slicing.md`
were **not modified by this task**; their working-tree modifications belong to
other members.

### D.1 Tests

| File | Change | Purpose |
|---|---|---|
| `tests/conftest.py` | Modified | Session GUI app, per-test state reset, display fixtures |
| `tests/reference_impl.py` | Modified | Independent histogram, convolution, smoothing, sharpening and gradient references |
| `tests/test_algorithms.py` | Modified | Index docstring for the split suite |
| `tests/test_gui.py` | Modified | GUI shell/viewer tests, including strict xfail for BUG-04 |
| `tests/test_image_io.py` | Modified | 8-bit load/save, BGR/RGB, alpha, metadata, CTk scaling |
| `tests/test_integration.py` | Modified | Cross-module chains and real system paths |
| `tests/test_intensity.py` | Modified | Full intensity coverage and validation |
| `tests/test_math_verification.py` | Modified | Independent exhaustive/reference checks |
| `tests/test_pipeline.py` | Modified | Pipeline state-machine coverage |
| `tests/test_slicing.py` | Modified | Slicing, bit planes, global/Otsu/adaptive thresholds |
| `tests/test_gui_panels.py` | **New** | Control panel tabs/routing and live histogram panel |
| `tests/test_histogram.py` | **New** | Equalization, matching, CLAHE; strict xfail for BUG-13 |
| `tests/test_noise.py` | **New** | Salt-and-pepper, Gaussian, speckle, bilateral |
| `tests/test_sharpening.py` | **New** | Laplacian, unsharp, high-boost, Sobel, Prewitt |
| `tests/test_smoothing.py` | **New** | Box, Gaussian, median, min, max; padding; BUG-15 recording |

### D.2 QA documentation and evidence

| File | Change | Purpose |
|---|---|---|
| `docs/qa/module-status-report.md` | Rewritten | Current module status and final counts |
| `docs/qa/test-plan.md` | Rewritten | Scope, strategy, traceability, risks |
| `docs/qa/test-cases.md` | Rewritten | All 281 functions / 826 cases with statuses |
| `docs/qa/test-results.md` | Rewritten | Final results, per-file counts, xfails, probes |
| `docs/qa/integration-report.md` | Rewritten | Integration paths and contracts |
| `docs/qa/bug-report.md` | Rewritten | BUG-01…BUG-15 with current statuses |
| `docs/qa/module-10-final-report.md` | Rewritten | This report |
| `docs/qa/pytest-output.txt` | Regenerated | Final pytest console output |
| `docs/qa/pytest-collected.txt` | Regenerated | All 826 collected node IDs |
| `docs/qa/test-results.xml` | Regenerated | JUnit XML (tests=826, failures=0, skipped=2 xfail encoding) |

### D.3 Mathematical documentation

| File | Change | Purpose |
|---|---|---|
| `docs/math/README.md` | Rewritten | Index, scope, conventions, reproduction |
| `docs/math/formulas.md` | Rewritten/extended | Formulas for all implemented families |
| `docs/math/mathematical-verification.md` | Rewritten | 42-property matrix, accuracy, limitations |
| `docs/math/examples.md` | Rewritten | 23 worked examples with actual output |
| `docs/math/verification-run.txt` | Regenerated | Raw independent recomputation log |

### D.4 Demo

| File | Change | Purpose |
|---|---|---|
| `docs/demo/README.md` | Rewritten | Setup, run, output inventory, GUI walkthrough, scope |
| `docs/demo/demo-scenarios.md` | Rewritten | Nine scenarios with real values and statuses |
| `docs/demo/demo.py` | Rewritten | Deterministic demo across all modules |
| `docs/demo/examples/demo-output.txt` | Regenerated | Exact report written by the demo |
| `docs/demo/examples/demo-console.txt` | Regenerated | Byte-identical console capture |
| `docs/demo/examples/outputs/hist_*.png` | **34 new files** (6) | New histogram outputs and side-by-sides |
| `docs/demo/examples/outputs/noise_*.png` | **New** (8) | New noise/denoising outputs and side-by-sides |
| `docs/demo/examples/outputs/sharp_*.png` | **New** (10) | New sharpening outputs and side-by-sides |
| `docs/demo/examples/outputs/smooth_*.png` | **New** (10) | New smoothing outputs and side-by-sides |

The outputs directory contains **67 PNG files** in total: 33 already tracked and
unchanged (byte-identical regeneration) plus 34 newly added files. Every new
processed image has a `_side_by_side.png` companion except the I/O roundtrip.

### D.5 Files deliberately not modified

| Path | Owner / reason |
|---|---|
| `src/algorithms/*` | Members 4–9; bugs documented, not fixed here |
| `src/core/*`, `src/gui/*` | Members 1–3; no QA change in this cycle |
| `main.py`, `requirements.txt`, `pyproject.toml` | Project owners |
| `README.md`, `.gitignore` | Project owners; other uncommitted edits present |
| `docs/math_formulas.md` | Member 5 slicing reference; preserved |
| `docs/task5_slicing.md` | Member 5 developer guide; preserved |

No git branch, commit, push or reset was performed. No existing modification was
reverted.

---

## E. Member 10 — What You Need to Study for the Project Discussion

### E.1 The one-paragraph version

Module 10 is the quality gate. You must be able to explain **what was tested,
how correctness was established independently, what fails and why, and how the
demo proves the system runs end to end**. You should not claim the project is
perfect: two strict xfails and several documented limitations exist, and the
report says so.

### E.2 Test architecture — be ready to explain

* **Why the suite is split by module:** `test_intensity.py`, `test_slicing.py`,
  `test_histogram.py`, `test_smoothing.py`, `test_sharpening.py`,
  `test_noise.py`, `test_pipeline.py`, `test_image_io.py`, `test_gui.py`,
  `test_gui_panels.py`, `test_integration.py`, `test_math_verification.py`.
* **What `tests/reference_impl.py` is for:** independent textbook/loop
  implementations so tests do not assert the production output against itself.
  It is not imported by the application.
* **Fixtures in `tests/conftest.py`:** one real Tk app per session, per-test
  state reset, display fixtures; `after` callbacks cancelled before teardown.
* **Parametrization:** one test function can produce many cases; explain the
  difference between **281 test functions** and **826 executed cases**.
* **Status semantics:** PASS / FAIL / XFAIL / XPASS / SKIP / BLOCKED /
  NOT IMPLEMENTED. Be able to say why JUnit shows `skipped="2"` while the suite
  reports **0 skipped** (xfail encoding).
* **Strict xfail:** if BUG-04 or BUG-13 is fixed silently, the test becomes
  XPASS and fails, forcing documentation to be updated.

### E.3 Mathematical core — formulas you may be asked to derive

| Topic | What to know |
|---|---|
| BT.601 luminance | `Y = 0.299R + 0.587G + 0.114B`; where each module rounds vs thresholds the float |
| Negative | `s = 255 − r`; grayscale exact, RGB operates on Y and can clip |
| Log | `s = c·ln(1+r)`, `c = 255/ln(256) ≈ 45.9851`; endpoints fixed, dark-boosting |
| Gamma | `s = 255(r/255)^γ`; γ<1 brightens, γ>1 darkens, γ=1 identity |
| Contrast stretch | three-segment piecewise linear map; continuity and monotonicity conditions |
| Slicing | inclusive `[A,B]`; binary vs preserve; RGB decision by Y |
| Bit planes | `b_k = (r >> k) & 1`; reconstruction `r & M`; full mask 255 = identity |
| Global threshold | strict `r > T`; `T=255` → all zero |
| Otsu | maximise `σ_B²(t) = (μ_Tω_0 − μ)² / (ω_0ω_1)`; `argmax` first max; undefined for one class |
| Adaptive | local mean `mean_k − C`, strict `>`; integral-image `O(1)` window sums |
| Histogram | counts, normalised CDF, `F[255]=1` |
| Equalization | `L[i] = round((CDF[i] − cdf_min)/(N − cdf_min)·255)`; constant image → identity LUT |
| Matching | `L[i] = min{j : F_ref[j] ≥ F_src[i]}` (searchsorted) |
| CLAHE | clip limit `max(1, floor(clip·n_t/256))`, redistribute excess, bilinear LUT blend; constant-tile defect |
| Convolution | flip kernel for true convolution; reflect/zero padding; `O(HWk²)` |
| Gaussian kernels | normalised binomial outer products: `/16`, `/256`, `/4096` |
| Median/min/max | order statistics over the window |
| Laplacian | 4-conn `[[0,-1,0],[-1,4,-1],[0,-1,0]]`, 8-conn `[[-1,-1,-1],[-1,8,-1],[-1,-1,-1]]`; `I + α∇²I` |
| Unsharp | `M = I − G_σ*I`, `s = I + amount·M` |
| High-boost | `s = A·I − B`; for constant `B=I`, so `(A−1)I` |
| Sobel/Prewitt | gradient kernels, magnitude `√(gx²+gy²)`, `I + strength·|∇I|` |
| Noise | salt/pepper split at `amount/2`; Gaussian additive; speckle `I(1+n)` |
| Bilateral | spatial × range Gaussian weights; edge-preserving, OpenCV-defined numerics |
| Pipeline | copy-on-load/apply; undo/redo stacks; shape/dtype validation; reset undoable |
| I/O | RGB at algorithm boundary, BGR at OpenCV file boundary; 8-bit only |

### E.4 Quantisation — a favourite discussion trap

The codebase uses **two** casts:

* **Truncation:** `np.clip(z,0,255).astype(np.uint8)` — intensity and
  sharpening. `127.5 → 127` (BUG-09).
* **Rounding:** `np.clip(np.rint(z),0,255).astype(np.uint8)` — smoothing and
  histogram. `22.5 → 22` under NumPy round-half-to-even.

Be ready to explain why tests use a one-grey-level tolerance for float formulas
and exact equality for integer/bitwise paths.

### E.5 Bugs — know the difference between “found”, “stale” and “open”

* **New this cycle:** BUG-13 (CLAHE constant image), BUG-14 (unsharp ±1),
  BUG-15 (float kernel size raw `TypeError`).
* **Resolved/stale:** BUG-01, BUG-02, BUG-03, BUG-07, BUG-12.
* **Open design limits:** BUG-04 (zoom), BUG-05 (16-bit), BUG-06 (RGB gamut),
  BUG-08 (uniform Otsu), BUG-09 (truncation), BUG-10 (2-channel label),
  BUG-11 (RGBA save).

For each, be able to give: module, one-line reproduction, expected vs actual,
severity, and whether it is a defect or a documented design choice.

### E.6 Demo — what to show and what to say

Run:

```bash
python docs/demo/demo.py
python main.py
```

Point out:

* deterministic inputs and `np.random.seed(2026)`;
* 67 output PNGs with side-by-side comparisons;
* the exact values: negative, log, gamma, bit planes 181→160/181, equalization
  `[0,0,128,255]`, matching `[10,11,12,13]`, Laplacian 50/90, Sobel/Prewitt edge
  row, noise statistics, bilateral MAE 11.504 → 2.476, pipeline undo/redo, exact
  PNG roundtrip;
* the demo was run twice with **identical SHA-256 hashes for all 67 files** and a
  byte-identical log;
* the GUI walkthrough: Open → controls → Apply → viewer/histograms update →
  Undo/Redo → Save → Reset → theme/zoom.

### E.7 Questions you should be able to answer

1. Why is 826 cases but only 281 test functions? Which are parametrized?
2. Why are there exactly two xfails, and why strict?
3. How do you know histogram equalization is correct without trusting the
   implementation? (independent CDF-min loop reference, exhaustive levels)
4. How is Otsu verified? (brute force over all 256 thresholds + random images)
5. Why can’t the suite claim exact RGB negative? (luminance-only + gamut clip)
6. What is the difference between truncation and rounding here, and where does
   each occur?
7. Why is CLAHE on a constant image wrong, and how is the defect kept visible?
8. What does the pipeline guarantee on failure? (state unchanged, shape/dtype
   validated, copies)
9. What is not tested, and why is that honest rather than hidden? (16-bit,
   exact bilateral, 4-channel save)
10. What would you fix first and why? (BUG-13 visible blow-out, then BUG-04,
    then the 16-bit policy)

### E.8 Artefacts to have open during the discussion

* `docs/qa/module-10-final-report.md` (this file)
* `docs/qa/test-results.md` and `docs/qa/test-cases.md`
* `docs/qa/bug-report.md`
* `docs/math/formulas.md`, `docs/math/mathematical-verification.md`,
  `docs/math/examples.md`
* `docs/math/verification-run.txt`
* `docs/demo/demo-scenarios.md` and `docs/demo/examples/demo-output.txt`
* `docs/qa/pytest-output.txt` and `docs/qa/test-results.xml`

### E.9 Scope discipline — say this clearly

Module 10 changed **only** tests and documentation/demo files. It did not modify
any algorithm, core, GUI or entry-point source, and it did not commit, push,
reset or rewrite another member’s work. Bugs in other members’ modules are
reported with reproductions, not silently patched.

---

## Final checklist

| Requirement | Status | Evidence |
|---|---|---|
| Test every implemented public algorithm or mark it NOT TESTED | DONE | Coverage matrix in §A.2 |
| Distinguish PASS/FAIL/XFAIL/SKIP/BLOCKED/NOT IMPLEMENTED | DONE | §A.2, `test-cases.md`, `test-results.md` |
| Run full suite and JUnit run | DONE | 826/824/2; `pytest-output.txt`, `test-results.xml` |
| Verify mathematics independently | DONE | `test_math_verification.py`, `verification-run.txt` |
| Run demo | DONE | 67 outputs, deterministic across two runs |
| Document bugs with reproduction/severity/status | DONE | `bug-report.md`, §C |
| Exact file-change report | DONE | §D |
| Stay inside authorized scope | DONE | §D.5; no source edits |
| No git commit/push/reset | DONE | working tree preserved |
