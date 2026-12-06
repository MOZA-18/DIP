# QA Test Cases — DIP Project (Module 10)

**Date:** 2026-12-06  
**Suite:** `tests/`  
**Collected:** 204 cases (203 passed, 1 xfailed)  
**Command:** `python -m pytest -q -rxX`

Each row describes one test function. A count in the “Variants” column means the
function is parametrized and every listed variant was executed. Full node IDs are
available in `docs/qa/pytest-collected.txt`.

Statuses: **PASSED**, **XFAIL** (known defect, expected failure), **BLOCKED**,
**NOT IMPLEMENTED**.

---

## 1. Intensity transforms — `tests/test_intensity.py` (48 cases)

| ID | Test | Variants | Purpose / input | Expected | Status |
|---|---|---|---|---|---|
| INT-01 | `test_negative_grayscale_exact` | 1 | `[0,1,127,128,254,255]` | `[255,254,128,127,1,0]` | PASSED |
| INT-02 | `test_negative_is_involution` | 1 | Apply negative twice | Original image | PASSED |
| INT-03 | `test_negative_preserves_shape_dtype_and_input` | 1 | Grayscale image | Same shape/dtype; input unchanged | PASSED |
| INT-04 | `test_negative_rgb_preserves_shape_dtype` | 1 | RGB primaries | Same shape/dtype | PASSED |
| INT-05 | `test_negative_rgb_neutral_pixels_invert_exactly` | 1 | Neutral RGB `(v,v,v)` | `(255-v)` ±1 per channel | PASSED |
| INT-06 | `test_negative_bgr_neutral_pixels_invert` | 1 | Neutral BGR, `color_order="BGR"` | Complement ±1 | PASSED |
| INT-07 | `test_log_transform_endpoints` | 1 | `0,255` | `0,255` | PASSED |
| INT-08 | `test_log_transform_matches_formula` | 1 | Gray fixture | `c·ln(1+r)`, max error ≤1 | PASSED |
| INT-09 | `test_log_transform_is_monotonic_non_decreasing` | 1 | 0..255 ramp | Non-decreasing | PASSED |
| INT-10 | `test_log_transform_boosts_dark_pixels` | 1 | `10,100,200` | Output > input | PASSED |
| INT-11 | `test_gamma_one_is_identity` | 1 | γ=1 | Exact original | PASSED |
| INT-12 | `test_gamma_matches_formula` | 4 | γ=0.25,0.5,2,3 | Formula, max error ≤1 | PASSED |
| INT-13 | `test_gamma_below_one_brightens` | 1 | γ=0.5 | Output ≥ input; dark pixel increases | PASSED |
| INT-14 | `test_gamma_above_one_darkens` | 1 | γ=2 | Output ≤ input; dark pixel decreases | PASSED |
| INT-15 | `test_gamma_endpoints_fixed` | 1 | 0,255; γ=0.25..4 | Endpoints unchanged | PASSED |
| INT-16 | `test_gamma_rejects_invalid_values` | 8 | 0, −1, −0.5, NaN, ±inf, True, “2” | `ValueError` | PASSED |
| INT-17 | `test_contrast_stretch_identity_when_control_points_are_corners` | 1 | r1=0,r2=255,s1=0,s2=255 | Exact identity | PASSED |
| INT-18 | `test_contrast_stretch_piecewise_formula` | 1 | r1=50,r2=200,s1=30,s2=220 | Three-segment formula, error ≤1 | PASSED |
| INT-19 | `test_contrast_stretch_is_continuous_at_control_points` | 1 | r=r1,r2 | Outputs s1,s2 ±1 | PASSED |
| INT-20 | `test_contrast_stretch_is_monotonic` | 1 | 0..255 ramp | Non-decreasing | PASSED |
| INT-21 | `test_contrast_stretch_degenerate_r1_zero_and_r2_255` | 1 | r1=0,r2=255 | Collapses to s1/s2 safely | PASSED |
| INT-22 | `test_contrast_stretch_rejects_invalid_control_points` | 11 | r1≥r2, out of range, s1>s2, NaN/inf, bool, string | `ValueError` | PASSED |
| INT-23 | `test_rejects_non_numpy_input` | 1 | Python list | `TypeError` | PASSED |
| INT-24 | `test_rejects_non_uint8_dtype` | 1 | float32, int32 | `TypeError` | PASSED |
| INT-25 | `test_rejects_empty_image` | 1 | `(0,0)` uint8 | `ValueError` | PASSED |
| INT-26 | `test_rejects_invalid_shapes` | 4 | `(2,2,1)`, `(2,2,2)`, `(2,2,4)`, `(4,)` | `ValueError` | PASSED |
| INT-27 | `test_rejects_invalid_color_order` | 1 | `"HSV"` | `ValueError` | PASSED |
| INT-28 | `test_does_not_mutate_rgb_input` | 1 | All intensity ops | Input unchanged | PASSED |

---

## 2. Slicing and thresholding — `tests/test_slicing.py` (80 cases)

### 2.1 Intensity slicing

| ID | Test | Variants | Purpose / input | Expected | Status |
|---|---|---|---|---|---|
| SLC-01 | `test_intensity_slice_binary_inclusive_bounds` | 1 | `[99,100,125,150,151]`, [100,150] | `[0,255,255,255,0]` | PASSED |
| SLC-02 | `test_intensity_slice_preserve_keeps_outside_pixels` | 1 | Same, preserve mode | `[99,255,255,255,151]` | PASSED |
| SLC-03 | `test_intensity_slice_rgb_uses_single_luminance_decision` | 1 | Red (Y=76.245), green (Y=149.685) | Red black, green white | PASSED |
| SLC-04 | `test_intensity_slice_rgb_preserve_keeps_outside_colour` | 1 | Same, preserve | Outside red kept | PASSED |
| SLC-05 | `test_intensity_slice_does_not_mutate_input` | 1 | Gray fixture | Input unchanged | PASSED |
| SLC-06 | `test_intensity_slice_rejects_invalid_arguments` | 7 | lower>upper, out of range, bad mode, float/bool bounds | `TypeError`/`ValueError` | PASSED |

### 2.2 Bit planes

| ID | Test | Variants | Purpose / input | Expected | Status |
|---|---|---|---|---|---|
| SLC-07 | `test_extract_bit_plane_known_value` | 8 | 181 = `10110101₂`, planes 0..7 | 255/0 per bit | PASSED |
| SLC-08 | `test_extract_bit_plane_rgb_is_per_channel` | 1 | RGB `(1,2,4)`, plane 2 | `(0,0,255)` | PASSED |
| SLC-09 | `test_extract_bit_plane_returns_only_0_and_255` | 1 | All 8 planes | Values ⊆ {0,255} | PASSED |
| SLC-10 | `test_extract_bit_plane_rejects_invalid_plane` | 5 | −1, 8, 1.0, True, “3” | `TypeError`/`ValueError` | PASSED |
| SLC-11 | `test_reconstruct_all_planes_is_identity` | 1 | 0..255 ramp, planes 0..7 | Exact identity | PASSED |
| SLC-12 | `test_reconstruct_selected_planes_known_value` | 1 | 181, planes [7,5] | 160 | PASSED |
| SLC-13 | `test_reconstruct_empty_plane_set_is_zero` | 1 | 181, planes [] | 0 | PASSED |
| SLC-14 | `test_reconstruct_duplicate_and_unordered_planes` | 1 | [5,7,5] vs [7,5] | Equal | PASSED |
| SLC-15 | `test_reconstruct_accepts_generator` | 1 | Generator (7,5) | 160 | PASSED |
| SLC-16 | `test_reconstruct_rejects_invalid_planes` | 5 | −1, 8, [1.0], [True], [“1”] | `TypeError`/`ValueError` | PASSED |
| SLC-17 | `test_reconstruct_rejects_string_and_integer_iterables` | 1 | “abc”, 5 | `TypeError` | PASSED |

### 2.3 Global and Otsu thresholding

| ID | Test | Variants | Purpose / input | Expected | Status |
|---|---|---|---|---|---|
| SLC-18 | `test_global_threshold_is_strictly_greater` | 1 | `[0,127,128,255]`, T=127 | `[0,0,255,255]` | PASSED |
| SLC-19 | `test_global_threshold_boundaries` | 1 | T=0, T=255 | `[0,255,255,255]`, all 0 | PASSED |
| SLC-20 | `test_global_threshold_rgb_uses_bt601_luminance` | 1 | Red, T=76 and 77 | White at 76, black at 77 | PASSED |
| SLC-21 | `test_global_threshold_rejects_invalid_threshold` | 5 | −1, 256, 1.0, True, “128” | `TypeError`/`ValueError` | PASSED |
| SLC-22 | `test_otsu_separates_bimodal_image` | 1 | 10/200 bimodal | Correct binary mask | PASSED |
| SLC-23 | `test_otsu_matches_independent_brute_force_search` | 1 | 10 seeded random images | Same as brute-force T | PASSED |
| SLC-24 | `test_otsu_output_is_binary` | 1 | Gray fixture | Shape/dtype; values ⊆ {0,255} | PASSED |
| SLC-25 | `test_otsu_rgb_bimodal_image` | 1 | RGB 10/200 | Correct mask | PASSED |
| SLC-26 | `test_otsu_uniform_image_has_deterministic_output` | 1 | Uniform 0,128,255 | Binary, deterministic, no crash | PASSED (limitation documented) |

### 2.4 Adaptive thresholding

| ID | Test | Variants | Purpose / input | Expected | Status |
|---|---|---|---|---|---|
| SLC-27 | `test_adaptive_constant_image_with_zero_offset_is_all_black` | 1 | Constant 100, c=0 | All 0 (strict `>`) | PASSED |
| SLC-28 | `test_adaptive_constant_image_with_positive_offset_is_all_white` | 1 | Constant 100, c=1 | All 255 | PASSED |
| SLC-29 | `test_adaptive_bright_centre_is_detected` | 1 | 3×3 100 with centre 200 | Only centre 255 | PASSED |
| SLC-30 | `test_adaptive_matches_naive_local_mean` | 3 | Random 11×9, block 3/5/7 | Same as naive loops | PASSED |
| SLC-31 | `test_adaptive_block_larger_than_image_matches_naive` | 1 | 4×5, block 9 | Same as naive | PASSED |
| SLC-32 | `test_adaptive_rgb_uses_luminance` | 1 | Red/green | Binary, same shape | PASSED |
| SLC-33 | `test_adaptive_rejects_invalid_block_size` | 7 | 2,4,1,0,−3,3.0,True | `TypeError`/`ValueError` | PASSED |
| SLC-34 | `test_adaptive_rejects_invalid_offset` | 5 | NaN, ±inf, True, “2” | `TypeError`/`ValueError` | PASSED |

### 2.5 Shared validation

| ID | Test | Variants | Purpose / input | Expected | Status |
|---|---|---|---|---|---|
| SLC-35 | `test_rejects_non_numpy_input` | 1 | Python list | `TypeError` | PASSED |
| SLC-36 | `test_rejects_non_uint8_dtype` | 3 | float32, int32, uint16 | `ValueError` | PASSED |
| SLC-37 | `test_rejects_invalid_shapes` | 4 | `(2,2,1)`, `(2,2,2)`, `(2,2,4)`, `(4,)` | `ValueError` | PASSED |
| SLC-38 | `test_luminance_reference_matches_implementation_decisions` | 1 | RGB primaries, T=29/76/77/149/150 | Matches BT.601 truth table | PASSED |

---

## 3. Pipeline — `tests/test_pipeline.py` (19 cases)

| ID | Test | Purpose | Expected | Status |
|---|---|---|---|---|
| PIP-01 | `test_initial_state_is_empty` | New pipeline | No image, no undo/redo, no-op calls | PASSED |
| PIP-02 | `test_load_copies_image_and_clears_history` | Load and mutate caller array | Pipeline copy unaffected; history cleared | PASSED |
| PIP-03 | `test_load_resets_previous_history` | Load after apply | Stacks/history cleared | PASSED |
| PIP-04 | `test_apply_returns_result_and_records_history` | Apply negative | Result, history, original preserved | PASSED |
| PIP-05 | `test_apply_uses_function_name_when_step_name_missing` | No step name | History = function name | PASSED |
| PIP-06 | `test_apply_forwards_positional_and_keyword_arguments` | gamma args | Correct forwarding | PASSED |
| PIP-07 | `test_apply_does_not_mutate_caller_image` | Apply negative | Caller array unchanged | PASSED |
| PIP-08 | `test_apply_protects_current_from_function_mutation` | Mutating function | Undo restores pre-call state | PASSED |
| PIP-09 | `test_apply_clips_and_casts_non_uint8_result` | +300 / −300 | Clip to 0..255, uint8 | PASSED |
| PIP-10 | `test_apply_rejects_non_ndarray_without_changing_state` | List result | `TypeError`; state unchanged | PASSED |
| PIP-11 | `test_apply_rejects_shape_change_without_changing_state` | Crop result | `ValueError`; state unchanged | PASSED |
| PIP-12 | `test_apply_exception_leaves_state_unchanged` | Function raises | Exception; state unchanged | PASSED |
| PIP-13 | `test_undo_redo_sequence` | Two negations | Exact A→B→C→B→A history | PASSED |
| PIP-14 | `test_undo_redo_with_empty_stack_is_noop` | Empty stacks | Current unchanged | PASSED |
| PIP-15 | `test_new_apply_after_undo_clears_redo` | Apply after undo | Redo cleared | PASSED |
| PIP-16 | `test_reset_restores_original_and_clears_history` | Reset after apply | Original; history empty; reset undoable | PASSED |
| PIP-17 | `test_undo_after_reset_restores_pre_reset_state` | Reset then undo | Pre-reset image/history | PASSED |
| PIP-18 | `test_reset_twice_keeps_original` | Reset twice | Original | PASSED |
| PIP-19 | `test_history_is_a_copy_in_undo_entries` | Tamper history | Undo history unaffected | PASSED |

---

## 4. Image I/O — `tests/test_image_io.py` (13 cases)

| ID | Test | Purpose | Expected | Status |
|---|---|---|---|---|
| IO-01 | `test_rgb_png_roundtrip_is_lossless` | Save/load RGB PNG | Exact array, uint8 | PASSED |
| IO-02 | `test_grayscale_png_roundtrip_is_lossless` | Save/load gray PNG | Exact 2-D array | PASSED |
| IO-03 | `test_save_converts_rgb_to_opencv_bgr` | Inspect file with cv2 | BGR = RGB reversed | PASSED |
| IO-04 | `test_load_converts_bgr_file_to_rgb` | Write BGR file | Loaded RGB | PASSED |
| IO-05 | `test_rgba_load_drops_alpha_channel` | RGBA PNG | Shape (H,W,3), RGB values | PASSED |
| IO-06 | `test_load_missing_file_raises_value_error` | Missing path | `ValueError` | PASSED |
| IO-07 | `test_save_to_missing_directory_raises_os_error` | Invalid directory | `OSError` | PASSED |
| IO-08 | `test_get_image_info_grayscale` | Gray | width/height/channels/mode/dtype | PASSED |
| IO-09 | `test_get_image_info_rgb` | RGB | width/height/channels/mode/dtype | PASSED |
| IO-10 | `test_to_ctk_image_downscales_and_preserves_aspect_ratio` | 100×200 → max 50 | (50,25) | PASSED |
| IO-11 | `test_to_ctk_image_does_not_upscale_small_images` | 100×200 → max 550 | (200,100) | PASSED |
| IO-12 | `test_to_ctk_image_supports_grayscale` | 40×80 → max 40 | (40,20) | PASSED |
| IO-13 | `test_to_ctk_image_minimum_size_is_one_pixel` | max (0,0) | (1,1) | PASSED |

---

## 5. GUI and system tests — `tests/test_gui.py` (15 cases)

| ID | Test | Purpose | Expected | Status |
|---|---|---|---|---|
| GUI-01 | `test_app_startup` | Real app creation | Title, empty pipeline, buttons disabled | PASSED |
| GUI-02 | `test_open_image_loads_real_file` | Real PNG + dialog monkeypatch | Pipeline/viewer loaded; buttons enabled | PASSED |
| GUI-03 | `test_open_invalid_image_reports_error` | Missing file | Error dialog; no image | PASSED |
| GUI-04 | `test_cancelled_open_does_nothing` | Empty dialog result | No state change | PASSED |
| GUI-05 | `test_save_image_writes_processed_array` | Apply + save | File equals pipeline current | PASSED |
| GUI-06 | `test_save_without_image_does_not_open_dialog` | No image | Silent return; no dialog | PASSED |
| GUI-07 | `test_apply_operation_undo_redo` | Apply negative via adapter | Pipeline/history/status/buttons correct | PASSED |
| GUI-08 | `test_apply_slicing_operation_through_pipeline` | Global threshold via adapter | Correct result/history | PASSED |
| GUI-09 | `test_reset_restores_original` | Reset | Original image; empty history | PASSED |
| GUI-10 | `test_theme_toggle` | Toggle twice | Dark→light→dark; labels update | PASSED |
| GUI-11 | `test_viewer_zoom_limits_and_fit` | 20 zoom-ins/outs | 4.0 / 0.2 / fit label | PASSED |
| GUI-12 | `test_viewer_renders_and_clears_images` | Render + clear | CTkImages set, then cleared | PASSED |
| GUI-13 | `test_viewer_can_render_clear_and_render_again` | Three cycles | No Tcl image error (regression) | PASSED |
| GUI-14 | `test_mount_control_panel_replaces_placeholder` | Mount hook | Placeholder destroyed; widget packed | PASSED |
| GUI-15 | `test_viewer_zoom_above_100_percent_enlarges_image` | Zoom 125% on 40×40 | Image should grow | **XFAIL** (BUG-04) |

---

## 6. Integration — `tests/test_integration.py` (9 cases)

| ID | Test | Path | Expected | Status |
|---|---|---|---|---|
| INTG-01 | `test_pipeline_with_intensity_negative_and_undo` | pipeline + intensity | Negative, undo/redo exact | PASSED |
| INTG-02 | `test_pipeline_with_slicing_threshold_and_undo` | pipeline + slicing | Threshold, undo/redo exact | PASSED |
| INTG-03 | `test_pipeline_chains_three_implemented_operations` | gamma → threshold → negative | 3-step history; undo to original | PASSED |
| INTG-04 | `test_pipeline_preserves_rgb_shape_through_intensity_and_slicing` | 10 algorithms chained | Same RGB shape/dtype | PASSED |
| INTG-05 | `test_pipeline_rejects_shape_changing_algorithm` | crop | `ValueError`; state unchanged | PASSED |
| INTG-06 | `test_file_io_pipeline_save_reload_roundtrip` | load → pipeline → save → load | Exact processed array | PASSED |
| INTG-07 | `test_all_implemented_algorithms_do_not_mutate_inputs` | all algorithms, gray/RGB | Inputs unchanged | PASSED |
| INTG-08 | `test_gui_adapter_chains_real_algorithms` | GUI open → gamma → Otsu → undo | History, shape, viewer, undo | PASSED |
| INTG-09 | `test_application_mainloop_startup_and_clean_shutdown` | subprocess `DIPStudioApp` | `STARTUP_OK`, return code 0 | PASSED |

---

## 7. Mathematical verification — `tests/test_math_verification.py` (20 cases)

| ID | Test | Variants | Independent check | Status |
|---|---|---|---|---|
| MATH-01 | `test_negative_formula_exhaustive` | 1 | All 0..255: `255-r` | PASSED |
| MATH-02 | `test_log_formula_exhaustive` | 1 | All 0..255 vs `c·ln(1+r)` | PASSED |
| MATH-03 | `test_gamma_formula_exhaustive` | 5 | All 0..255 vs `255(r/255)^γ` | PASSED |
| MATH-04 | `test_contrast_stretch_matches_reference` | 1 | All 0..255 vs piecewise reference | PASSED |
| MATH-05 | `test_bit_plane_extraction_exhaustive` | 1 | All 0..255 × 8 planes vs formula | PASSED |
| MATH-06 | `test_bit_plane_reconstruction_exhaustive` | 1 | All 0..255, six subsets vs bitmask | PASSED |
| MATH-07 | `test_otsu_matches_brute_force` | 3 | Bimodal, ramp, uniform vs brute force | PASSED |
| MATH-08 | `test_otsu_matches_brute_force_on_random_images` | 1 | 20 seeded random images | PASSED |
| MATH-09 | `test_adaptive_threshold_matches_naive_integral_image` | 4 | Blocks 3/5/7/11 vs naive loops | PASSED |
| MATH-10 | `test_global_threshold_truth_table` | 1 | T=0,1,127,128,254,255 | PASSED |
| MATH-11 | `test_intensity_slice_truth_table` | 1 | Four bands, binary/preserve | PASSED |

---

## 8. Cases that are not testable

| Area | Reason | Status |
|---|---|---|
| Histogram equalization/matching/CLAHE | `histogram.py` is 0 bytes | NOT IMPLEMENTED |
| Box/Gaussian/median/min/max | `smoothing.py` is 0 bytes | NOT IMPLEMENTED |
| Laplacian/unsharp/high-boost/Sobel/Prewitt | `sharpening.py` is 0 bytes | NOT IMPLEMENTED |
| Noise generation/adaptive median/bilateral | `noise.py` is 0 bytes | NOT IMPLEMENTED |
| GUI sliders/tabs/apply buttons | `control_panel.py` is 0 bytes | NOT IMPLEMENTED |
| Live before/after histograms | `histogram_panel.py` is 0 bytes | NOT IMPLEMENTED |
| End-to-end GUI algorithm workflow | Depends on control panel | BLOCKED |

No expected values are invented for these cases.
