# QA Test Plan — DIP Project (Module 10)

**Version:** 1.0  
**Date:** 2026-12-06  
**Owner:** Module 10 — QA Testing, Math Docs & Demo  
**Branch under test:** `qa/module-10` (integration of `main` + `origin/dev`)  
**Application:** Spatial Domain Image Enhancement Studio

---

## 1. Objective

Verify the functionality that is **actually implemented** in the repository:

* correctness of `src/algorithms/intensity.py`;
* correctness of `src/algorithms/slicing.py`;
* correctness of `src/core/pipeline.py` and `src/core/image_io.py`;
* the implemented GUI shell and viewer in `src/gui/app.py` and
  `src/gui/image_viewer.py`;
* integration paths that exist between those modules;
* mathematical correctness against independent reference implementations.

The plan does **not** pretend that the empty Histogram, Smoothing, Sharpening,
Noise, control-panel or histogram-panel modules work.

---

## 2. Scope

### 2.1 In scope

| Area | Functions / features |
|---|---|
| Intensity | `negative`, `log_transform`, `gamma_correction`, `contrast_stretching`, `apply_to_luminance` |
| Slicing | `intensity_slice`, `extract_bit_plane`, `reconstruct_from_planes`, `global_threshold`, `otsu_threshold`, `adaptive_threshold` |
| Pipeline | `load`, `apply`, `undo`, `redo`, `reset`, history, shape/dtype contract |
| Image I/O | `load_image`, `save_image`, `to_ctk_image`, `get_image_info` |
| GUI shell | startup, toolbar actions, status bar, theme, viewer render/clear, zoom limits, mount hooks |
| Integration | I/O → pipeline → algorithms → save/reload; GUI → pipeline → algorithms |
| Mathematics | all formulas used by the above, including independent verification |

### 2.2 Out of scope (not implemented)

* `src/algorithms/histogram.py`
* `src/algorithms/smoothing.py`
* `src/algorithms/sharpening.py`
* `src/algorithms/noise.py`
* `src/gui/control_panel.py`
* `src/gui/histogram_panel.py`

These files are 0 bytes at audit time. No tests are written against imaginary
APIs and no expected outputs are invented for them. They are recorded as
`NOT IMPLEMENTED` or `BLOCKED` in the results.

### 2.3 Environment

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
| Tk | 8.6 (real display available; GUI tests executed) |

The project declares `customtkinter>=5.2.2`; tests were executed with 6.0.0.
No new runtime dependency was introduced for testing.

---

## 3. Test strategy

### 3.1 Unit testing

Each public algorithm function is tested for:

* expected mathematical output on deterministic arrays;
* grayscale and RGB shapes;
* dtype and shape preservation;
* input immutability;
* boundary values (0, 255, lower/upper bounds);
* invalid types, dtypes, shapes, empty arrays;
* parameter validation (gamma, control points, planes, thresholds, block size,
  offset);
* RGB luminance behaviour (BT.601) where applicable.

### 3.2 Mathematical verification

Expected values are **not** copied from the implementation. Two independent
techniques are used:

1. **Textbook formulas** evaluated with `float64` in the tests (log, gamma,
   contrast stretch, bit planes, threshold truth tables).
2. **Independent reference algorithms** in `tests/reference_impl.py`:
   * brute-force Otsu search over all 256 thresholds;
   * naive local-mean adaptive threshold with explicit loops and edge padding;
   * BT.601 luminance formula;
   * piecewise contrast stretch.

Exhaustive checks cover all 256 `uint8` values for bit-plane extraction and
reconstruction. Randomised checks use fixed seeds for reproducibility.

### 3.3 Integration testing

Only paths that exist are tested:

* `image_io.load_image` → `ImagePipeline.load` → `apply(intensity/slicing)` →
  `image_io.save_image` → `load_image`;
* pipeline chaining of three implemented operations with undo/redo;
* GUI `open_image` → `apply_operation` → viewer/status → `undo`/`redo` →
  `save_image`;
* pipeline rejection of shape-changing or non-array results;
* all implemented algorithms preserving shape/dtype/no-mutation when chained.

Paths requiring Member 3 or Modules 6–9 are documented as blocked.

### 3.4 System testing

* Real `DIPStudioApp` instantiation with a real Tk display.
* Real mainloop start and clean shutdown in a subprocess.
* Real file open/save through monkeypatched Tk dialogs (only the dialog boundary
  is mocked; the image pipeline and disk I/O are real).
* Real viewer rendering and clearing.
* Error dialog path for a missing file.

### 3.5 Edge-case testing

* Empty arrays (where the contract is meaningful).
* All-zero and all-255 images.
* Uniform images (Otsu undefined case).
* Values exactly at thresholds and slice bounds.
* `r1=0`, `r2=255`, `lower=upper`, `threshold=0/255`.
* `gamma` at 0, negative, NaN, infinity, boolean and string.
* Non-finite contrast control points, booleans, strings.
* Bit planes −1, 8, floats, booleans.
* Adaptive block sizes even, <3, floats, booleans; `c` NaN/inf/boolean/string.
* RGB saturated primaries (gamut clipping).
* 16-bit file input (manual probe; documented limitation).
* Repeated viewer render/clear cycles (regression for the fixed Tk image bug).

### 3.6 Regression testing

* Full suite run before and after the viewer fix.
* The viewer clear/render defect is covered by
  `test_viewer_can_render_clear_and_render_again`.
* Existing functionality (open/save/undo/redo/reset, algorithms) was re-run
  after the fix; no regressions.

---

## 4. Test data

* Small deterministic arrays in `tests/conftest.py` (`gray_image`, `rgb_image`).
* Exhaustive `np.arange(256).reshape(16, 16)` ramps.
* Fixed-seed random arrays (`np.random.default_rng(2026)`, `12345`, etc.).
* Temporary PNG files created with `tmp_path` and Pillow/OpenCV.
* Real `DIPStudioApp` instance for GUI tests.
* Synthetic demo images generated by `docs/demo/demo.py` (deterministic).

No external dataset or network access is required.

---

## 5. Entry and exit criteria

### Entry criteria

* Repository available and dependencies installed.
* Implemented modules import successfully.
* Tk display available for GUI/system tests (otherwise GUI tests skip).

### Exit criteria

* All in-scope tests executed.
* No unexplained failures.
* Known defects documented with reproduction and severity.
* Mathematical examples independently checked.
* Demo executed successfully and outputs saved.
* Unimplemented modules clearly marked, not counted as passing features.

---

## 6. Traceability matrix

| Requirement / function | Test file(s) | Representative tests |
|---|---|---|
| Image negative | `test_intensity.py`, `test_math_verification.py` | `test_negative_grayscale_exact`, `test_negative_formula_exhaustive` |
| Log transform | `test_intensity.py`, `test_math_verification.py` | `test_log_transform_matches_formula` |
| Gamma correction | `test_intensity.py`, `test_math_verification.py` | `test_gamma_matches_formula`, `test_gamma_formula_exhaustive` |
| Contrast stretching | `test_intensity.py`, `test_math_verification.py` | `test_contrast_stretch_piecewise_formula`, `test_contrast_stretch_matches_reference` |
| RGB luminance handling | `test_intensity.py`, `test_slicing.py` | `test_negative_rgb_neutral_pixels_invert_exactly`, `test_global_threshold_rgb_uses_bt601_luminance` |
| Intensity slicing | `test_slicing.py`, `test_math_verification.py` | `test_intensity_slice_binary_inclusive_bounds`, `test_intensity_slice_truth_table` |
| Bit-plane extraction | `test_slicing.py`, `test_math_verification.py` | `test_extract_bit_plane_known_value`, `test_bit_plane_extraction_exhaustive` |
| Bit-plane reconstruction | `test_slicing.py`, `test_math_verification.py` | `test_reconstruct_all_planes_is_identity`, `test_bit_plane_reconstruction_exhaustive` |
| Global threshold | `test_slicing.py`, `test_math_verification.py` | `test_global_threshold_is_strictly_greater`, `test_global_threshold_truth_table` |
| Otsu threshold | `test_slicing.py`, `test_math_verification.py` | `test_otsu_matches_independent_brute_force_search`, `test_otsu_matches_brute_force_on_random_images` |
| Adaptive threshold | `test_slicing.py`, `test_math_verification.py` | `test_adaptive_matches_naive_local_mean`, `test_adaptive_threshold_matches_naive_integral_image` |
| Pipeline undo/redo | `test_pipeline.py` | `test_undo_redo_sequence`, `test_new_apply_after_undo_clears_redo` |
| Pipeline shape/dtype contract | `test_pipeline.py`, `test_integration.py` | `test_apply_rejects_shape_change_without_changing_state`, `test_pipeline_preserves_rgb_shape_through_intensity_and_slicing` |
| Image I/O | `test_image_io.py` | `test_rgb_png_roundtrip_is_lossless`, `test_save_converts_rgb_to_opencv_bgr` |
| GUI startup/actions | `test_gui.py`, `test_integration.py` | `test_app_startup`, `test_open_image_loads_real_file`, `test_save_image_writes_processed_array` |
| GUI viewer | `test_gui.py` | `test_viewer_renders_and_clears_images`, `test_viewer_can_render_clear_and_render_again`, `test_viewer_zoom_limits_and_fit` |
| System mainloop | `test_integration.py` | `test_application_mainloop_startup_and_clean_shutdown` |

---

## 7. Risk register

| Risk | Impact | Mitigation |
|---|---|---|
| Empty modules mistaken for complete | False completion claims | Status report uses 0-byte evidence; tests do not target them |
| Main/dev divergence | Testing wrong revision | QA branch merges both; branch/commit documented |
| GUI tests flaky on Windows Tcl | False failures | One session Tk interpreter; cancel delayed callbacks; display probe |
| RGB gamut clipping | “Negative” does not invert saturated colours exactly | Documented as mathematical limitation; neutral-pixel test + math docs |
| 16-bit input | Silent data loss | Manual probe + bug report; 8-bit scope stated |
| Rounding/truncation | ±1 grey level | Tolerance of 1 grey level where appropriate; documented |
| Otsu on uniform image | Undefined threshold | Test only determinism/no-crash; documented limitation |

---

## 8. Commands

From the repository root:

```bash
# Install dependencies (once)
python -m venv venv
venv\Scripts\activate          # Windows
pip install -r requirements.txt

# Run the full QA suite
python -m pytest -q

# Run with expected-failure and skip details
python -m pytest -q -rxX

# Run one area
python -m pytest tests/test_intensity.py -v
python -m pytest tests/test_slicing.py -v
python -m pytest tests/test_pipeline.py tests/test_image_io.py -v
python -m pytest tests/test_gui.py tests/test_integration.py -v
python -m pytest tests/test_math_verification.py -v

# Machine-readable results
python -m pytest --junitxml=docs/qa/test-results.xml
```

---

## 9. Test status definitions

| Status | Meaning |
|---|---|
| PASSED | Executed; actual result matches expected. |
| FAILED | Executed; actual result differs from expected. |
| BLOCKED | Cannot execute because a required module/feature is missing. |
| NOT IMPLEMENTED | The feature under test does not exist. |
| NOT TESTED | Exists but was not executed in this cycle. |
| XFAIL | Executed and failed as expected because of a documented known defect. |

No test is reported as PASSED unless it was actually executed in this cycle.
