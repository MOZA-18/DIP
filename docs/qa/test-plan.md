# QA Test Plan — DIP Project (Module 10)

**Version:** 2.0
**Date:** 2026-12-12
**Owner:** Module 10 — QA Testing, Math Docs & Demo
**Branch under test:** `feat/member10-qa` (working tree at `1ad5f86` plus uncommitted changes)
**Application:** Spatial Domain Image Enhancement Studio

---

## 1. Objective

Verify, against the code that actually exists in the working tree:

* correctness of all six algorithm modules in `src/algorithms/`;
* correctness of `src/core/pipeline.py` and `src/core/image_io.py`;
* the main window, viewer, control panel and histogram panel in `src/gui/`;
* integration paths between I/O, pipeline, algorithms and GUI;
* mathematical correctness against independent reference implementations;
* the documented defects, so known limitations are not counted as passes.

---

## 2. Scope

### 2.1 In scope

| Area | Functions / features |
|---|---|
| Intensity | `negative`, `log_transform`, `gamma_correction`, `contrast_stretching`, `apply_to_luminance`, `is_valid_number` |
| Slicing | `intensity_slice`, `extract_bit_plane`, `reconstruct_from_planes`, `global_threshold`, `otsu_threshold`, `adaptive_threshold` |
| Histogram | `compute_histogram`, `histogram_equalization`, `histogram_matching`, `clahe` |
| Smoothing | `pad_image`, `get_windows`, `convert_result`, `box_filter`, `gaussian_filter`, `median_filter`, `min_filter`, `max_filter` |
| Sharpening | `laplacian_sharpening`, `unsharp_masking`, `high_boost_filtering`, `sobel_sharpening`, `prewitt_sharpening` |
| Noise | `add_salt_pepper_noise`, `add_gaussian_noise`, `add_speckle_noise`, `bilateral_filter` |
| Pipeline | `load`, `apply`, `undo`, `redo`, `reset`, history, shape/dtype contract |
| Image I/O | `load_image`, `save_image`, `to_ctk_image`, `get_image_info` |
| GUI | startup, toolbar, theme, viewer render/clear/zoom, control-panel tabs and apply buttons, live histograms |
| Integration | I/O → pipeline → algorithms → save/reload; GUI → pipeline → algorithms → viewer/histograms |
| Mathematics | all formulas used by the above, with independent references |

### 2.2 Out of scope

* 16-bit image fidelity: the loader wraps modulo 256 (BUG-05). The project
  contract is 8-bit.
* Exact photographic complement for saturated RGB negatives: the documented
  design applies transforms to luminance only (BUG-06).
* CLAHE on a constant image: behaviour is defective (BUG-13) and is recorded as
  a strict xfail rather than a pass.
* GUI zoom above 100%: defective (BUG-04), recorded as a strict xfail.

### 2.3 Environment

| Item | Value |
|---|---|
| OS | Windows (win32) |
| Python | 3.13.5 |
| NumPy | 2.5.5 |
| OpenCV | 5.1.0 |
| Pillow | 12.3.0 |
| CustomTkinter | 6.0.0 |
| Matplotlib | 3.11.2 |
| pytest | 9.1.1 |
| Tk | 8.6 (real display available; GUI tests executed) |

The project's declared dependencies are used; no new runtime dependency was added
for testing.

---

## 3. Test strategy

### 3.1 Unit testing

Each public algorithm function is tested for:

* expected mathematical output on deterministic arrays;
* grayscale and RGB shapes;
* dtype and shape preservation;
* input immutability;
* boundary values (0, 255, lower/upper bounds);
* invalid types, dtypes, shapes and empty arrays where meaningful;
* parameter validation (gamma, control points, planes, thresholds, block size,
  kernel size, padding, alpha, amount, boost, strength, clip limit, tile grid);
* RGB luminance behaviour (BT.601) where applicable.

### 3.2 Mathematical verification

Expected values are **not** copied from the implementation. Independent
techniques used:

1. **Textbook formulas** evaluated in `float64` (log, gamma, contrast stretch,
   bit planes, thresholds, histogram CDF, convolution kernels).
2. **Independent reference algorithms** in `tests/reference_impl.py`:
   * explicit loop convolution with reflect padding;
   * loop-based box/Gaussian/median/min/max filters;
   * Laplacian, unsharp, high-boost, Sobel/Prewitt references;
   * CDF-min equalization and CDF matching built with explicit loops;
   * brute-force Otsu over all 256 thresholds;
   * naive local-mean adaptive threshold;
   * BT.601 luminance and piecewise contrast stretch.

Exhaustive checks cover all 256 `uint8` values for point formulas and bit
planes. Randomised checks use fixed seeds.

### 3.3 Integration testing

* `image_io.load_image` → `ImagePipeline.load` → operations → `save_image` →
  `load_image`;
* pipeline chains that include every algorithm module, with undo/redo/reset;
* control-panel apply buttons routed through `DIPStudioApp.apply_operation`;
* histogram panel updating from real pipeline arrays;
* shape-changing or non-array results rejected by the pipeline;
* all public algorithms preserving shape/dtype/no-mutation when chained.

### 3.4 System testing

* Real `DIPStudioApp` instantiation with a real Tk display.
* Real mainloop start and clean shutdown in a subprocess.
* Real file open/save through monkeypatched Tk dialogs (only the dialog boundary
  is mocked; disk I/O and the pipeline are real).
* Viewer rendering/clearing and panel mounting.

### 3.5 Edge-case testing

* Empty, all-zero, all-255 and uniform arrays.
* Values exactly at thresholds, slice bounds and control points.
* Degenerate contrast parameters (`r1=0`, `r2=255`), `lower=upper`.
* Non-finite / boolean / string parameters.
* Bit planes −1, 8, floats, booleans.
* Adaptive block sizes even, <3, floats, booleans; offset NaN/inf/bool/string.
* Histogram clip limits ≤0, NaN, ±inf, booleans, strings; invalid tile grids.
* Smoothing kernel sizes 1, 2, 4, 8, 0, −3, booleans, float 3.0; invalid padding.
* Sharpening alpha/amount/boost/strength ≤0, NaN, ±inf; even/zero kernel sizes.
* Noise determinism with fixed seeds; clipping at 0/255; multiplicative scaling.
* Small images (1×1, 1×5, 2×2, 3×3) through convolution and threshold paths.
* RGB saturated primaries (gamut clipping).
* 16-bit file input (manual probe; documented limitation).

### 3.6 Regression testing

* Full suite executed twice with identical results.
* The viewer clear/render defect is covered by
  `test_viewer_can_render_clear_and_render_again`.
* Documented defects use `xfail(strict=True)` so a silent fix turns into a
  failure that forces the test to be updated.

---

## 4. Test data

* Small deterministic arrays in `tests/conftest.py` (`gray_image`, `rgb_image`).
* Exhaustive `np.arange(256).reshape(16, 16)` ramps.
* Fixed-seed random arrays (`np.random.default_rng(2026)`, etc.).
* Temporary PNG files created with `tmp_path` and Pillow/OpenCV.
* A real `DIPStudioApp` instance for GUI tests (session fixture).
* Deterministic synthetic demo images generated by `docs/demo/demo.py`.

No external dataset or network access is required.

---

## 5. Entry and exit criteria

**Entry:** repository available, dependencies installed, implemented modules
import successfully, Tk display available for GUI tests (otherwise GUI tests skip
by fixture, not fail).

**Exit:** all in-scope tests executed; no unexplained failures; known defects
documented with reproduction and severity; mathematical examples independently
checked; demo executed and outputs reproduced; every unexecuted item labelled
`NOT TESTED` rather than passed.

---

## 6. Traceability matrix

| Requirement / function | Test file(s) | Representative tests |
|---|---|---|
| Image negative | `test_intensity.py`, `test_math_verification.py` | `test_negative_grayscale_exact`, `test_negative_formula_exhaustive` |
| Log transform | `test_intensity.py`, `test_math_verification.py` | `test_log_transform_matches_formula` |
| Gamma correction | `test_intensity.py`, `test_math_verification.py` | `test_gamma_matches_formula`, `test_gamma_formula_exhaustive` |
| Contrast stretching | `test_intensity.py`, `test_math_verification.py` | `test_contrast_stretch_piecewise_formula`, `test_contrast_stretch_matches_reference` |
| Luminance helpers | `test_intensity.py` | `test_apply_to_luminance_custom_transform_*`, `test_is_valid_number` |
| Intensity slicing | `test_slicing.py`, `test_math_verification.py` | `test_intensity_slice_binary_inclusive_bounds`, `test_intensity_slice_truth_table` |
| Bit-plane extraction/reconstruction | `test_slicing.py`, `test_math_verification.py` | `test_extract_bit_plane_known_value`, `test_bit_plane_*_exhaustive` |
| Global / Otsu / adaptive threshold | `test_slicing.py`, `test_math_verification.py` | `test_global_threshold_is_strictly_greater`, `test_otsu_matches_independent_brute_force_search`, `test_adaptive_matches_naive_local_mean` |
| Histogram counts/CDF | `test_histogram.py` | `test_compute_histogram_known_counts_and_cdf` |
| Histogram equalization | `test_histogram.py`, `test_math_verification.py` | `test_histogram_equalization_known_value`, `test_histogram_equalization_matches_reference_exhaustively` |
| Histogram matching | `test_histogram.py`, `test_math_verification.py` | `test_histogram_matching_ramp_to_ramp_shifts_levels`, `test_histogram_matching_matches_reference_on_random_images` |
| CLAHE | `test_histogram.py`, `test_math_verification.py` | `test_clahe_one_tile_with_high_clip_limit_equals_global_equalization`, `test_clahe_*` |
| Padding / windows / conversion | `test_smoothing.py` | `test_pad_image_*`, `test_get_windows_shape_and_values`, `test_convert_result_clips_and_rounds` |
| Box / Gaussian / median / min / max | `test_smoothing.py`, `test_math_verification.py` | `test_filters_match_independent_reference`, `test_gaussian_kernels_are_normalised_binomial_approximations` |
| Laplacian / unsharp / high-boost | `test_sharpening.py`, `test_math_verification.py` | `test_laplacian_impulse_matches_reference`, `test_unsharp_masking_matches_reference`, `test_high_boost_matches_reference` |
| Sobel / Prewitt | `test_sharpening.py`, `test_math_verification.py` | `test_sobel_matches_reference_on_a_vertical_edge`, `test_prewitt_matches_reference_on_a_vertical_edge` |
| Salt-and-pepper / Gaussian / speckle | `test_noise.py` | `test_*_known_sequence_is_reproducible`, `test_*_preserves_shape_dtype_and_input` |
| Bilateral filter | `test_noise.py` | `test_bilateral_filter_preserves_a_step_edge`, `test_bilateral_filter_reduces_gaussian_noise` |
| Pipeline undo/redo/contract | `test_pipeline.py`, `test_integration.py` | `test_undo_redo_sequence`, `test_pipeline_chains_all_implemented_modules` |
| Image I/O | `test_image_io.py` | `test_rgb_png_roundtrip_is_lossless`, `test_save_converts_rgb_to_opencv_bgr` |
| GUI shell/viewer | `test_gui.py` | `test_app_startup`, `test_viewer_can_render_clear_and_render_again` |
| GUI control/histogram panels | `test_gui_panels.py` | `test_control_panel_applies_histogram_equalization`, `test_histogram_panel_draws_original_and_processed` |

---

## 7. Risk register

| Risk | Impact | Mitigation |
|---|---|---|
| GUI tests flaky on Windows Tcl | False failures | One session Tk interpreter; delayed callbacks cancelled; display probe |
| RGB gamut clipping | RGB negative is not an exact complement for saturated colours | Documented as a design limitation; neutral-pixel identity tested |
| 16-bit input | Silent data loss | Manual probe and BUG-05; 8-bit scope stated |
| Truncation vs rounding | ±1 grey level in intensity/sharpening | Tolerance of one grey level where appropriate; BUG-09/14 documented |
| Otsu on uniform image | Undefined threshold | Determinism tested; BUG-08 documented |
| CLAHE constant image | Defective output | Strict xfail (BUG-13); documented in demo |
| Random noise | Non-reproducible results | Reseed NumPy before every call; exact RNG sequence reproduced |
| OpenCV bilateral filter | Version-dependent numerics | Property-based tests (edge preservation, noise reduction), not exact arrays |

---

## 8. Commands

From the repository root:

```bash
python -m pytest -q -rxX
python -m pytest -q -rxX --junitxml=docs/qa/test-results.xml
python -m pytest --collect-only -q
python docs/demo/demo.py
```

Per-area:

```bash
python -m pytest tests/test_intensity.py tests/test_slicing.py -v
python -m pytest tests/test_histogram.py tests/test_smoothing.py -v
python -m pytest tests/test_sharpening.py tests/test_noise.py -v
python -m pytest tests/test_pipeline.py tests/test_image_io.py -v
python -m pytest tests/test_gui.py tests/test_gui_panels.py -v
python -m pytest tests/test_integration.py tests/test_math_verification.py -v
```

---

## 9. Test status definitions

| Status | Meaning |
|---|---|
| PASSED | Executed; actual result matches expected. |
| FAILED | Executed; actual result differs from expected. |
| XFAIL | Executed and failed as expected because of a documented known defect. |
| XPASS | Unexpected pass; must be reviewed (strict xfail turns it into a failure). |
| SKIPPED | Not executed because a stated precondition was unavailable. |
| BLOCKED | Cannot execute because a required module/feature is missing. |
| NOT IMPLEMENTED | The feature under test does not exist. |
| NOT TESTED | Exists but was not executed in this cycle, with a reason. |

No test is reported as PASSED unless it was actually executed in this cycle.
