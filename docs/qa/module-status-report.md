# Module Status Report — DIP Project

**Project:** Spatial Domain Image Enhancement Studio
**QA owner:** Module 10 (QA Testing, Math Docs & Demo)
**Audit date:** 2026-12-12
**Branch under test:** `feat/member10-qa`
**Repository state:** working tree at commit `1ad5f86` plus the team's uncommitted
integration changes. The working tree is the source of truth for this audit; every
statement below was re-verified against the files and by executing the code.

---

## 1. Executive summary

All six algorithm modules and both Member 3 GUI panels are now implemented:

* `src/algorithms/`: `intensity.py`, `slicing.py`, `histogram.py`,
  `smoothing.py`, `sharpening.py`, `noise.py`;
* `src/gui/`: `control_panel.py` (five tabs with apply buttons) and
  `histogram_panel.py` (live original/processed luminance histograms), both
  mounted by `DIPStudioApp`;
* `src/core/`: pipeline and image I/O;
* `src/gui/app.py` + `image_viewer.py`: main window and viewer.

**Verified test result in this working tree:**

```text
826 test cases collected
824 passed
2 xfailed (documented defects BUG-04 and BUG-13)
0 failed
0 errors
0 skipped
```

The suite is split by module and includes independent mathematical references.
Two expected failures are intentional and strict:

* `BUG-04` — viewer zoom above 100% does not enlarge the image;
* `BUG-13` — CLAHE maps a constant image to an extreme value.

All other observed defects are documented in `docs/qa/bug-report.md`; none is
hidden or counted as a passing feature.

---

## 2. Status legend

| Status | Meaning |
|---|---|
| **COMPLETE** | Implemented and exercised by tests; documented limitations listed. |
| **PARTIALLY COMPLETE** | Main path works, but a documented feature or edge case is missing. |
| **NOT IMPLEMENTED** | No meaningful implementation exists. |
| **BLOCKED** | Testing depends on an unavailable component or environment. |
| **NOT TESTED** | Implementation exists but was not executed in this cycle. |

---

## 3. Summary table

| # | Member / module | Files | Status | Evidence |
|---|---|---|---|---|
| 1 | Team lead: pipeline + image I/O | `src/core/pipeline.py`, `src/core/image_io.py` | **COMPLETE** (8-bit); 16-bit limitation BUG-05 | 19 pipeline + 13 I/O tests pass |
| 2 | Main window + viewer | `src/gui/app.py`, `src/gui/image_viewer.py` | **COMPLETE**; zoom >100% defect BUG-04 | 15 GUI tests: 14 pass, 1 strict xfail |
| 3 | Controls + histogram UI | `src/gui/control_panel.py`, `src/gui/histogram_panel.py` | **COMPLETE**; histogram tab exposes global equalization only | 10 panel integration tests pass |
| 4 | Point Processing I: Intensity | `src/algorithms/intensity.py` | **COMPLETE**; RGB gamut limitation BUG-06 | 60 tests + math checks pass |
| 5 | Point Processing II: Slicing | `src/algorithms/slicing.py` | **COMPLETE**; uniform-Otsu limitation BUG-08 | 248 tests + brute-force checks pass |
| 6 | Histogram processing | `src/algorithms/histogram.py` | **COMPLETE**; CLAHE constant-image defect BUG-13 | 60 tests: 59 pass, 1 strict xfail |
| 7 | Spatial smoothing | `src/algorithms/smoothing.py` | **COMPLETE**; float kernel-size TypeError BUG-15 | 200 tests pass |
| 8 | Sharpening + edges | `src/algorithms/sharpening.py` | **COMPLETE**; unsharp ±1 quantisation BUG-14 | 136 tests pass |
| 9 | Noise + denoising | `src/algorithms/noise.py` | **COMPLETE**; no parameter validation, global RNG | 22 tests pass |
| 10 | QA, math docs, demo | `tests/`, `docs/qa/`, `docs/math/`, `docs/demo/` | **COMPLETE** | 826 cases executed; docs and demo regenerated |

---

## 4. Module-by-module audit

### 4.1 Member 1 — Core pipeline and image I/O

**Responsibility:** sequential enhancement pipeline, undo/redo history, safe
image loading/saving, NumPy ↔ CTkImage conversion.

**Implemented:**
* `ImagePipeline.load`, `apply`, `undo`, `redo`, `reset`, `has_image`,
  `can_undo`, `can_redo`, `history`.
* Shape/dtype contract enforcement in `apply`; non-`uint8` results are clipped
  and cast; non-array results and shape changes are rejected without mutating
  state.
* Copy-on-load and copy-on-apply semantics.
* `load_image`, `save_image`, `to_ctk_image`, `get_image_info`.
* `main.py` entry point creates `DIPStudioApp` and enters `mainloop`.

**Documented limitations:**
* 16-bit images are silently wrapped modulo 256 by `astype(np.uint8)` (`256 → 0`)
  instead of being scaled or rejected — BUG-05.
* `get_image_info` calls any non-1-channel 3-D array “RGB”, including 2-channel
  arrays — BUG-10.
* `save_image` has no explicit 4-channel handling; the loader drops alpha, so the
  normal GUI path stays at 2-D or 3-channel RGB — BUG-11.

**Tests:** `tests/test_pipeline.py` (19), `tests/test_image_io.py` (13), both
fully passing.

**Status: COMPLETE** for the declared 8-bit contract.

---

### 4.2 Member 2 — Main window and image viewer

**Responsibility:** CustomTkinter window, toolbar, original/processed viewer,
zoom/fit controls, theme toggle.

**Implemented:**
* `DIPStudioApp` toolbar (Open, Save, Reset, Undo, Redo, theme), status bar,
  panel mounting, and the generic `apply_operation` adapter.
* `ImageViewer` with fit-to-screen, zoom limits 0.2–4.0, debounced resize
  rendering.
* The previously reported Tk image-lifecycle crash on re-render after `clear()`
  (BUG-03) is fixed and regression-tested.

**Documented limitation:** `to_ctk_image` caps scale at `1.0`, so the zoom label
can show 125–400% while the rendered image keeps its native size — BUG-04.

**Tests:** `tests/test_gui.py` (15: 14 pass, 1 strict xfail for BUG-04).

**Status: COMPLETE**, with one documented viewer defect.

---

### 4.3 Member 3 — Controls and histogram UI

**Responsibility:** tabbed parameter sidebar (Point, Histogram, Smoothing,
Sharpening, Noise), sliders/dropdowns/apply buttons, embedded live Matplotlib
before/after histograms.

**Implemented:**
* `ControlPanel` builds all five tabs. Buttons import the algorithm lazily and
  route it through `DIPStudioApp.apply_operation`, so history/undo/redo/rendering
  stay owned by the shell.
* Point tab: negative, log, gamma slider, contrast stretching, global threshold,
  intensity slice with lower/upper sliders, bit-plane extract/reconstruct, Otsu,
  adaptive threshold.
* Histogram tab: equalization.
* Smoothing tab: kernel-size menu (3/5/7) and five filters.
* Sharpening tab: unsharp amount slider, high-boost factor slider, Laplacian,
  Sobel, Prewitt.
* Noise tab: salt-and-pepper amount slider, Gaussian noise, speckle noise,
  bilateral filter.
* `HistogramPanel` renders original and processed luminance histograms with
  BT.601 rounding, and an explicit “No image” state.
* `DIPStudioApp` instantiates and mounts both panels at startup.

**Scope note:** histogram matching and CLAHE are implemented and tested at the
algorithm level but the Histogram tab exposes only global equalization. This is a
control-surface gap, not a missing algorithm.

**Tests:** `tests/test_gui_panels.py` (10) plus GUI tests; all pass.

**Status: COMPLETE.**

---

### 4.4 Member 4 — Intensity transforms

**Implemented:** `apply_to_luminance`, `is_valid_number`, `negative`,
`log_transform`, `gamma_correction`, `contrast_stretching`.

* Grayscale and RGB (RGB via YCrCb luminance, chroma preserved).
* Validation of dtype/shape/colour order and all numeric parameters.
* Documented behaviour: RGB output is luminance-only, so saturated colours are
  gamut-clipped and are not exact photographic complements (BUG-06); the
  `uint8` cast truncates, giving at most one grey level of error (BUG-09).

**Tests:** `tests/test_intensity.py` (60), plus formula checks in
`tests/test_math_verification.py`. All pass.

**Status: COMPLETE** implementation and GUI-wired.

---

### 4.5 Member 5 — Slicing and thresholding

**Implemented:** `intensity_slice`, `extract_bit_plane`,
`reconstruct_from_planes`, `global_threshold`, `otsu_threshold`,
`adaptive_threshold`.

* Inclusive slice bounds, binary/preserve modes, one BT.601 decision per RGB
  pixel.
* Bit planes 0–7, reconstruct via OR-ed bit mask, generators/duplicates accepted.
* Strict `>` global threshold; Otsu using between-class variance; adaptive local
  mean via an integral image with edge-replicated padding.
* Empty images are now rejected consistently with `ValueError` (the old BUG-07
  is resolved in this working tree).
* Otsu remains mathematically undefined on a single-class image; the code
  deterministically returns threshold 0 (`128 → 255`) — BUG-08.

**Tests:** `tests/test_slicing.py` (248, including empty-image coverage), plus
brute-force Otsu and naive adaptive references in
`tests/test_math_verification.py`. All pass.

**Status: COMPLETE** implementation and GUI-wired.

---

### 4.6 Member 6 — Histogram processing

**Implemented:** `compute_histogram` (counts + normalised CDF),
`histogram_equalization` (CDF-min LUT), `histogram_matching` (CDF mapping with
`searchsorted`), `clahe` (tile histograms, clip-limit redistribution, bilinear
interpolation of tile LUTs).

* Grayscale and RGB (luminance-only; chroma preserved).
* Parameter validation for image, `clip_limit` and `tile_grid_size`.
* One-tile, effectively unclipped CLAHE equals global equalization (verified).
* **Defect BUG-13:** constant-tile redistribution spreads a single occupied bin
  across all 256 bins, so a uniform region can map to an extreme value
  (`42 → 255`) instead of staying unchanged. Captured by a strict xfail.

**Tests:** `tests/test_histogram.py` (60: 59 pass, 1 xfail) and independent
reference comparisons in `tests/test_math_verification.py`.

**Status: COMPLETE**, with BUG-13 documented.

---

### 4.7 Member 7 — Spatial smoothing

**Implemented:** `pad_image`, `get_windows`, `convert_result`, `box_filter`,
`gaussian_filter`, `median_filter`, `min_filter`, `max_filter`.

* 3/5/7 kernels, `zero`/`reflect` padding, grayscale and RGB.
* Binomial Gaussian kernels (3×3 = 1/16, 5×5 = 1/256, 7×7 = 1/4096), normalised.
* Results rounded (not truncated) and clipped.
* **Defect BUG-15:** a float `kernel_size` such as `3.0` passes the membership
  check and then fails inside `np.pad` with a raw `TypeError` instead of the
  documented `ValueError`.

**Tests:** `tests/test_smoothing.py` (200) plus independent loop references for
every filter, all kernel sizes and both padding modes; all pass.

**Status: COMPLETE**, with BUG-15 documented.

---

### 4.8 Member 8 — Sharpening and edge enhancement

**Implemented:** `laplacian_sharpening` (4/8 connectivity),
`unsharp_masking`, `high_boost_filtering`, `sobel_sharpening`,
`prewitt_sharpening`.

* Custom even-kernel-rejecting convolution with reflect padding, grayscale and
  RGB.
* Positive finite parameter validation and connectivity validation.
* **Defect BUG-14:** float32 arithmetic plus truncation means an ideal no-op
  constant image can lose one grey level under unsharp masking
  (`77 → 76`).

**Tests:** `tests/test_sharpening.py` (136) against independent loop-based
references; all pass.

**Status: COMPLETE**, with BUG-14 documented.

---

### 4.9 Member 9 — Noise and adaptive denoising

**Implemented:** `add_salt_pepper_noise` (half salt, half pepper),
`add_gaussian_noise` (additive normal, clipped), `add_speckle_noise`
(multiplicative `I + I·n`, clipped), `bilateral_filter` (OpenCV).

* Deterministic under a fixed NumPy seed; tests reproduce the exact RNG call
  sequence.
* Bilateral filter preserves edges at low colour sigma and reduces noise on a
  noisy constant image.

**Documented limitations:**
* The noise generators use the global NumPy RNG and do not validate `amount`,
  `sigma`, `mean`, `d` or the bilateral sigmas (negative values can produce
  surprising but deterministic results). Not counted as a feature.
* `bilateral_filter` delegates to OpenCV, so its numerical output is
  implementation-defined beyond the tested properties.

**Tests:** `tests/test_noise.py` (22), all pass.

**Status: COMPLETE.**

---

### 4.10 Member 10 — QA, math docs and demo

**Delivered:**
* `tests/`: 826 cases across unit, edge-case, integration, system and independent
  mathematical verification (281 test functions).
* `tests/reference_impl.py`: independent BT.601, histogram equalization/matching
  LUTs, loop convolution, box/Gaussian/median/min/max filters, Laplacian,
  unsharp, high-boost, Sobel/Prewitt, brute-force Otsu, naive adaptive threshold,
  piecewise contrast stretch.
* `docs/qa/`: this report, test plan, test cases, test results, integration
  report, bug report, final report, raw pytest output and JUnit XML.
* `docs/math/`: formulas for all six modules, verification report, worked
  examples, independent recomputation log.
* `docs/demo/`: executable deterministic demo covering all modules, regenerated
  inputs/outputs/logs.
* Test-infrastructure work: session-wide Tk app and reliable teardown.

**Status: COMPLETE.**

---

## 5. README claims vs. verified reality

| README claim | Verified reality |
|---|---|
| Six algorithm modules under `src/algorithms/` | All six implemented and exercised; see §3. |
| GUI tabbed controls and live histograms | `ControlPanel` and `HistogramPanel` implemented and mounted; 10 integration tests pass. |
| Pipeline, undo/redo, image I/O integrated | Verified by tests; 8-bit path only (BUG-05 for 16-bit). |
| Main window and viewer work | Verified; one documented zoom defect (BUG-04). |
| Mathematical documentation | `docs/math/` and `docs/math_formulas.md` cover all implemented formulas. |

---

## 6. What can be tested now

**Yes (all executed in this cycle):**
* All public functions in all six algorithm modules.
* Pipeline load/apply/undo/redo/reset and its dtype/shape contract.
* 8-bit PNG grayscale/RGB I/O, BGR↔RGB, RGBA alpha dropping, CTkImage scaling.
* GUI startup, open/save/reset/undo/redo, theme, viewer, zoom limits, mounting.
* Control panel apply buttons for every tab and histogram panel rendering.
* Cross-module chains: I/O → pipeline → all algorithm modules → save/reload.
* Independent mathematical verification of linear, morphological and
  histogram operations.

**Not tested / not claimed:**
* 16-bit image fidelity (documented defect BUG-05).
* Exact photographic complement for saturated RGB negatives (design limitation
  BUG-06).
* CLAHE constant-image identity (documented defect BUG-13).
* Zoom above 100% enlargement (documented defect BUG-04).
* Noise-filter numerical equality to a specific reference for OpenCV's bilateral
  filter (property-based tests only).

No unimplemented feature is presented as working.
