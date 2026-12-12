# QA Test Cases — DIP Project (Module 10)

**Date:** 2026-12-12
**Suite:** `tests/`
**Collected:** **826 cases / 281 test functions**
**Command:** `python -m pytest -q -rxX`
**Result:** **824 passed, 2 xfailed, 0 failed, 0 skipped**

Each row describes one test function. A count in the “Cases” column means the
function is parametrized and every variant was executed. Full node IDs are in
`docs/qa/pytest-collected.txt`. Statuses: **PASSED**, **XFAIL** (documented
known defect, expected failure). There are no BLOCKED, SKIPPED or NOT
IMPLEMENTED cases in this cycle.

---

## 1. Intensity transforms — `tests/test_intensity.py` (60 cases)

| ID | Test | Cases | Purpose / expected | Status |
|---|---|---:|---|---|
| INT-01 | `test_negative_grayscale_exact` | 1 | `s = 255 - r` on known values | PASSED |
| INT-02 | `test_negative_is_involution` | 1 | Applying negative twice restores input | PASSED |
| INT-03 | `test_negative_preserves_shape_dtype_and_input` | 1 | Same shape/dtype; input unchanged | PASSED |
| INT-04 | `test_negative_rgb_preserves_shape_dtype` | 1 | RGB shape/dtype preserved | PASSED |
| INT-05 | `test_negative_rgb_neutral_pixels_invert_exactly` | 1 | Neutral `(v,v,v)` → `255-v` ±1 | PASSED |
| INT-06 | `test_negative_bgr_neutral_pixels_invert` | 1 | `color_order="BGR"` neutral inversion | PASSED |
| INT-07 | `test_log_transform_endpoints` | 1 | `0→0`, `255→255` | PASSED |
| INT-08 | `test_log_transform_matches_formula` | 1 | `c·ln(1+r)`, max error ≤1 | PASSED |
| INT-09 | `test_log_transform_is_monotonic_non_decreasing` | 1 | 0..255 ramp non-decreasing | PASSED |
| INT-10 | `test_log_transform_boosts_dark_pixels` | 1 | Dark pixels increase | PASSED |
| INT-11 | `test_gamma_one_is_identity` | 1 | γ=1 exact identity | PASSED |
| INT-12 | `test_gamma_matches_formula` | 4 | γ=0.25,0.5,2,3 formula, error ≤1 | PASSED |
| INT-13 | `test_gamma_below_one_brightens` | 1 | γ=0.5 output ≥ input | PASSED |
| INT-14 | `test_gamma_above_one_darkens` | 1 | γ=2 output ≤ input | PASSED |
| INT-15 | `test_gamma_endpoints_fixed` | 1 | Endpoints fixed for γ=0.25..4 | PASSED |
| INT-16 | `test_gamma_rejects_invalid_values` | 8 | 0, negative, NaN, ±inf, bool, string | PASSED |
| INT-17 | `test_contrast_stretch_identity_when_control_points_are_corners` | 1 | Corner control points → identity | PASSED |
| INT-18 | `test_contrast_stretch_piecewise_formula` | 1 | Three-segment formula, error ≤1 | PASSED |
| INT-19 | `test_contrast_stretch_is_continuous_at_control_points` | 1 | `r1→s1`, `r2→s2` ±1 | PASSED |
| INT-20 | `test_contrast_stretch_is_monotonic` | 1 | Non-decreasing on ramp | PASSED |
| INT-21 | `test_contrast_stretch_degenerate_r1_zero_and_r2_255` | 1 | Degenerate slopes handled | PASSED |
| INT-22 | `test_contrast_stretch_rejects_invalid_control_points` | 11 | `r1≥r2`, out of range, `s1>s2`, non-finite, bool/string | PASSED |
| INT-23 | `test_rejects_non_numpy_input` | 1 | Python list → `TypeError` | PASSED |
| INT-24 | `test_rejects_non_uint8_dtype` | 1 | float/int dtype → `TypeError` | PASSED |
| INT-25 | `test_rejects_empty_image` | 1 | `(0,0)` → `ValueError` | PASSED |
| INT-26 | `test_rejects_invalid_shapes` | 4 | 1/2/4-channel and 1-D rejected | PASSED |
| INT-27 | `test_rejects_invalid_color_order` | 1 | `"HSV"` → `ValueError` | PASSED |
| INT-28 | `test_does_not_mutate_rgb_input` | 1 | All intensity ops leave input intact | PASSED |
| INT-29 | `test_apply_to_luminance_custom_transform_on_grayscale` | 1 | Custom transform applied to gray | PASSED |
| INT-30 | `test_apply_to_luminance_custom_transform_on_neutral_rgb` | 1 | Custom transform applied to Y | PASSED |
| INT-31 | `test_is_valid_number` | 10 | Numeric types accepted, bool/NaN/str rejected | PASSED |

---

## 2. Slicing, bit planes and thresholding — `tests/test_slicing.py` (248 cases)

### 2.1 Intensity slicing

| ID | Test | Cases | Purpose / expected | Status |
|---|---|---:|---|---|
| SLC-01 | `test_intensity_slice_binary_inclusive_bounds` | 1 | Inclusive `[100,150]`, binary 0/255 | PASSED |
| SLC-02 | `test_intensity_slice_preserve_keeps_outside_pixels` | 1 | Outside values preserved | PASSED |
| SLC-03 | `test_intensity_slice_boundary_bands` | 5 | Bands at 0, 255, single level, full range | PASSED |
| SLC-04 | `test_all_slicing_functions_reject_empty_image` | 6 | Every public function rejects `(0,0)` | PASSED |
| SLC-05 | `test_intensity_slice_accepts_numpy_integer_bounds` | 1 | NumPy integer bounds accepted | PASSED |
| SLC-06 | `test_intensity_slice_rgb_uses_single_luminance_decision` | 1 | Red/green decided by BT.601 Y | PASSED |
| SLC-07 | `test_intensity_slice_rgb_preserve_keeps_outside_colour` | 1 | Outside RGB kept unchanged | PASSED |
| SLC-08 | `test_intensity_slice_does_not_mutate_input` | 1 | Input unchanged | PASSED |
| SLC-09 | `test_intensity_slice_preserves_dimensions_and_dtype` | 8 | Gray/RGB shapes preserved | PASSED |
| SLC-10 | `test_intensity_slice_rejects_invalid_arguments` | 13 | Bad bounds, mode, types | PASSED |

### 2.2 Bit planes

| ID | Test | Cases | Purpose / expected | Status |
|---|---|---:|---|---|
| SLC-11 | `test_extract_bit_plane_known_value` | 8 | 181 = `10110101₂`, planes 0..7 | PASSED |
| SLC-12 | `test_extract_bit_plane_powers_of_two_and_endpoints` | 1 | 0,1,2,4,…,128,255 bit patterns | PASSED |
| SLC-13 | `test_extract_bit_plane_rgb_is_per_channel` | 1 | Per-channel extraction | PASSED |
| SLC-14 | `test_extract_bit_plane_returns_only_0_and_255` | 1 | Output subset {0,255} | PASSED |
| SLC-15 | `test_extract_bit_plane_dimensions_and_immutability` | 8 | Shape/dtype/input preserved | PASSED |
| SLC-16 | `test_extract_bit_plane_rejects_invalid_plane` | 8 | −1, 8, float, bool, string | PASSED |
| SLC-17 | `test_reconstruct_all_planes_is_identity` | 1 | Planes 0..7 → identity | PASSED |
| SLC-18 | `test_reconstruct_matches_weighted_sum_of_extracted_planes` | 1 | Bitmask equals weighted plane sum | PASSED |
| SLC-19 | `test_reconstruct_selected_planes_known_value` | 1 | 181 with {7,5} → 160 | PASSED |
| SLC-20 | `test_reconstruct_empty_plane_set_is_zero` | 1 | Empty set → 0 | PASSED |
| SLC-21 | `test_reconstruct_duplicate_and_unordered_planes` | 1 | Duplicates/ordering harmless | PASSED |
| SLC-22 | `test_reconstruct_accepts_generator_set_and_ndarray` | 1 | Any iterable of ints accepted | PASSED |
| SLC-23 | `test_reconstruct_preserves_dimensions_dtype_and_input` | 8 | Shape/dtype/input preserved | PASSED |
| SLC-24 | `test_reconstruct_rejects_invalid_planes` | 8 | −1, 8, float, bool in iterable | PASSED |
| SLC-25 | `test_reconstruct_rejects_string_bytes_and_non_iterables` | 5 | `"abc"`, bytes, int rejected | PASSED |

### 2.3 Global and Otsu thresholding

| ID | Test | Cases | Purpose / expected | Status |
|---|---|---:|---|---|
| SLC-26 | `test_global_threshold_is_strictly_greater` | 1 | `>` comparison, not `≥` | PASSED |
| SLC-27 | `test_global_threshold_boundaries` | 1 | T=0 and T=255 extremes | PASSED |
| SLC-28 | `test_global_threshold_rgb_uses_bt601_luminance` | 1 | RGB decided by Y | PASSED |
| SLC-29 | `test_global_threshold_dimensions_dtype_and_immutability` | 8 | Shape/dtype/input preserved | PASSED |
| SLC-30 | `test_global_threshold_rejects_invalid_threshold` | 9 | −1, 256, float, bool, string | PASSED |
| SLC-31 | `test_otsu_separates_bimodal_image` | 1 | Correct mask for 10/200 image | PASSED |
| SLC-32 | `test_otsu_boundary_extremes_and_adjacent_levels` | 1 | Adjacent two-level images | PASSED |
| SLC-33 | `test_otsu_matches_independent_brute_force_search` | 1 | Random images vs loop search | PASSED |
| SLC-34 | `test_otsu_output_is_binary` | 1 | Shape/dtype; values {0,255} | PASSED |
| SLC-35 | `test_otsu_rgb_bimodal_image` | 1 | RGB bimodal separation | PASSED |
| SLC-36 | `test_otsu_uniform_image_has_deterministic_output` | 1 | Uniform image deterministic (BUG-08) | PASSED |
| SLC-37 | `test_otsu_preserves_dimensions_and_dtype` | 8 | Shape/dtype preserved | PASSED |

### 2.4 Adaptive thresholding

| ID | Test | Cases | Purpose / expected | Status |
|---|---|---:|---|---|
| SLC-38 | `test_adaptive_constant_image_with_zero_offset_is_all_black` | 1 | c=0, strict `>` → all 0 | PASSED |
| SLC-39 | `test_adaptive_constant_image_with_positive_and_negative_offsets` | 1 | c>0 all white, c<0 all black | PASSED |
| SLC-40 | `test_adaptive_bright_centre_is_detected` | 1 | Only bright centre becomes 255 | PASSED |
| SLC-41 | `test_adaptive_defaults_and_numpy_numeric_parameters` | 1 | Defaults and NumPy scalars | PASSED |
| SLC-42 | `test_adaptive_matches_naive_local_mean` | 4 | Blocks 3/5/7/11 vs naive loops | PASSED |
| SLC-43 | `test_adaptive_block_larger_than_image_matches_naive` | 1 | Block > image size | PASSED |
| SLC-44 | `test_adaptive_rgb_uses_luminance` | 1 | RGB decided by Y | PASSED |
| SLC-45 | `test_adaptive_dimensions_dtype_and_immutability` | 8 | Shape/dtype/input preserved | PASSED |
| SLC-46 | `test_adaptive_rejects_invalid_block_size` | 11 | Even, <3, float, bool | PASSED |
| SLC-47 | `test_adaptive_rejects_invalid_offset` | 8 | NaN, ±inf, bool, string | PASSED |

### 2.5 Shared validation

| ID | Test | Cases | Purpose / expected | Status |
|---|---|---:|---|---|
| SLC-48 | `test_rejects_non_numpy_input` | 24 | List/scalar input rejected | PASSED |
| SLC-49 | `test_rejects_non_uint8_dtype` | 30 | float/int/uint16 rejected | PASSED |
| SLC-50 | `test_rejects_invalid_shapes` | 30 | 1/2/4-channel and 1-D rejected | PASSED |
| SLC-51 | `test_luminance_reference_matches_implementation_decisions` | 1 | BT.601 truth table | PASSED |

---

## 3. Histogram processing — `tests/test_histogram.py` (60 cases)

| ID | Test | Cases | Purpose / expected | Status |
|---|---|---:|---|---|
| HIS-01 | `test_compute_histogram_known_counts_and_cdf` | 1 | Counts and normalised CDF exact | PASSED |
| HIS-02 | `test_compute_histogram_cdf_is_non_decreasing_and_normalised` | 1 | CDF monotone, ends at 1 | PASSED |
| HIS-03 | `test_compute_histogram_rgb_uses_rounded_bt601_luminance` | 1 | RGB histogram uses `rint(Y)` | PASSED |
| HIS-04 | `test_compute_histogram_does_not_mutate_input` | 1 | Input unchanged | PASSED |
| HIS-05 | `test_compute_histogram_rejects_invalid_image` | 6 | Type/dtype/shape/empty validation | PASSED |
| HIS-06 | `test_histogram_equalization_known_value` | 1 | CDF-min LUT on `[0,0,1,2]` | PASSED |
| HIS-07 | `test_histogram_equalization_full_ramp_is_identity` | 1 | 0..255 ramp unchanged | PASSED |
| HIS-08 | `test_histogram_equalization_constant_image_is_unchanged` | 1 | Constant image identity | PASSED |
| HIS-09 | `test_histogram_equalization_matches_independent_reference_on_random_images` | 1 | Loop LUT reference | PASSED |
| HIS-10 | `test_histogram_equalization_preserves_shape_dtype_and_input` | 1 | Shape/dtype/input preserved | PASSED |
| HIS-11 | `test_histogram_equalization_rgb_neutral_matches_grayscale` | 1 | Neutral RGB same as gray | PASSED |
| HIS-12 | `test_histogram_equalization_is_monotonic_on_ramp` | 1 | Monotone mapping | PASSED |
| HIS-13 | `test_histogram_matching_ramp_to_ramp_shifts_levels` | 1 | Ramp→ramp maps 0..3→10..13 | PASSED |
| HIS-14 | `test_histogram_matching_bimodal_shifts_levels` | 1 | Source levels map to reference | PASSED |
| HIS-15 | `test_histogram_matching_constant_source_maps_to_reference_maximum` | 1 | Constant source → reference max | PASSED |
| HIS-16 | `test_histogram_matching_matches_independent_reference_on_random_images` | 1 | Loop matching reference | PASSED |
| HIS-17 | `test_histogram_matching_preserves_shape_dtype_and_input` | 1 | Shape/dtype/input preserved | PASSED |
| HIS-18 | `test_histogram_matching_rgb_neutral_matches_grayscale` | 1 | Neutral RGB same as gray | PASSED |
| HIS-19 | `test_histogram_matching_rejects_invalid_images` | 4 | Source/reference validation | PASSED |
| HIS-20 | `test_clahe_one_tile_with_high_clip_limit_equals_global_equalization` | 1 | 1×1 tile unclipped = equalization | PASSED |
| HIS-21 | `test_clahe_constant_image_is_unchanged` | 1 | Constant image should be a no-op | **XFAIL** (BUG-13) |
| HIS-22 | `test_clahe_constant_image_with_single_pixel_tiles_is_unchanged` | 1 | 1×1-pixel tiles identity | PASSED |
| HIS-23 | `test_clahe_large_clip_limit_preserves_uniform_image` | 1 | Very large clip limit identity | PASSED |
| HIS-24 | `test_clahe_output_shape_dtype_and_input` | 1 | Shape/dtype/input preserved | PASSED |
| HIS-25 | `test_clahe_small_and_odd_sized_images` | 5 | 1×N, N×1, odd sizes | PASSED |
| HIS-26 | `test_clahe_tile_grid_larger_than_image_is_clamped` | 1 | Tile grid clamped to image | PASSED |
| HIS-27 | `test_clahe_rejects_invalid_clip_limit` | 8 | ≤0, NaN, ±inf, bool, string | PASSED |
| HIS-28 | `test_clahe_rejects_invalid_tile_grid` | 8 | Non-pair, zero/negative, float, bool | PASSED |
| HIS-29 | `test_clahe_rejects_invalid_image` | 5 | Type/dtype/shape/empty | PASSED |
| HIS-30 | `test_clahe_is_not_a_noop_on_a_non_uniform_image` | 1 | Real image changes contrast | PASSED |

---

## 4. Spatial smoothing — `tests/test_smoothing.py` (200 cases)

| ID | Test | Cases | Purpose / expected | Status |
|---|---|---:|---|---|
| SMO-01 | `test_filter_preserves_grayscale_shape_and_dtype` | 5 | Five filters preserve gray shape/dtype | PASSED |
| SMO-02 | `test_filter_preserves_rgb_shape_and_dtype` | 5 | Five filters preserve RGB shape/dtype | PASSED |
| SMO-03 | `test_filter_does_not_modify_original_image` | 5 | Inputs unchanged | PASSED |
| SMO-04 | `test_box_filter_center_value` | 1 | 3×3 box average | PASSED |
| SMO-05 | `test_gaussian_filter_center_value` | 1 | Binomial 3×3 centre | PASSED |
| SMO-06 | `test_median_filter_center_value` | 1 | Median centre | PASSED |
| SMO-07 | `test_min_filter_center_value` | 1 | Minimum centre | PASSED |
| SMO-08 | `test_max_filter_center_value` | 1 | Maximum centre | PASSED |
| SMO-09 | `test_pad_image_zero_and_reflect_match_numpy` | 1 | Padding matches `np.pad` | PASSED |
| SMO-10 | `test_pad_image_rgb_pads_spatial_axes_only` | 1 | Colour axis not padded | PASSED |
| SMO-11 | `test_pad_image_rejects_invalid_kernel_size` | 7 | 1,2,4,8,0,−3,bool | PASSED |
| SMO-12 | `test_pad_image_float_kernel_size_is_not_validated_cleanly` | 1 | Records BUG-15 raw error | PASSED |
| SMO-13 | `test_filters_reject_float_kernel_size_with_type_error` | 5 | Five filters, float size → `TypeError` | PASSED |
| SMO-14 | `test_pad_image_rejects_invalid_padding` | 5 | Bad padding names | PASSED |
| SMO-15 | `test_pad_image_rejects_invalid_shape` | 4 | 1-D/2-channel etc. | PASSED |
| SMO-16 | `test_get_windows_shape_and_values` | 1 | Sliding-window shape/content | PASSED |
| SMO-17 | `test_convert_result_clips_and_rounds` | 1 | `rint` and clip | PASSED |
| SMO-18 | `test_gaussian_filter_center_value_for_larger_kernels` | 3 | 5×5 and 7×7 centres | PASSED |
| SMO-19 | `test_gaussian_kernels_are_normalised_binomial_approximations` | 1 | Kernel sums = 1, binomial | PASSED |
| SMO-20 | `test_box_filter_known_3x3_average` | 1 | Exact 3×3 average | PASSED |
| SMO-21 | `test_box_filter_corner_uses_reflect_padding` | 1 | Reflect corner value | PASSED |
| SMO-22 | `test_box_filter_corner_uses_zero_padding` | 1 | Zero corner value | PASSED |
| SMO-23 | `test_median_filter_removes_a_single_impulse` | 1 | Median removes salt impulse | PASSED |
| SMO-24 | `test_filters_preserve_constant_image` | 5 | Constant image unchanged | PASSED |
| SMO-25 | `test_filters_preserve_shape_dtype_for_all_kernel_sizes` | 5 | 3/5/7 across filters | PASSED |
| SMO-26 | `test_filters_do_not_mutate_rgb_input` | 5 | RGB inputs unchanged | PASSED |
| SMO-27 | `test_min_filter_is_not_greater_than_input_and_max_not_smaller` | 1 | Order statistics bounds | PASSED |
| SMO-28 | `test_filters_match_independent_reference` | 30 | Five filters × sizes × padding vs loops | PASSED |
| SMO-29 | `test_filters_reject_invalid_kernel_size` | 35 | Five filters × invalid sizes | PASSED |
| SMO-30 | `test_filters_reject_invalid_padding` | 25 | Five filters × bad padding | PASSED |
| SMO-31 | `test_filters_reject_non_uint8_image` | 5 | dtype rejection | PASSED |
| SMO-32 | `test_filters_reject_invalid_image_shape` | 15 | Shape rejection across filters | PASSED |
| SMO-33 | `test_filters_handle_small_images` | 20 | 1×1 … 3×3 images | PASSED |

---

## 5. Sharpening and edges — `tests/test_sharpening.py` (136 cases)

| ID | Test | Cases | Purpose / expected | Status |
|---|---|---:|---|---|
| SHP-01 | `test_sharpening_preserves_shape_dtype_and_input` | 5 | Five functions preserve contract | PASSED |
| SHP-02 | `test_sharpening_handles_small_images` | 20 | Tiny images across functions | PASSED |
| SHP-03 | `test_sharpening_rejects_invalid_images` | 30 | Type/dtype/shape/empty | PASSED |
| SHP-04 | `test_laplacian_impulse_matches_reference` | 2 | 4/8 connectivity vs reference | PASSED |
| SHP-05 | `test_laplacian_constant_image_is_unchanged` | 1 | Constant image exact | PASSED |
| SHP-06 | `test_laplacian_alpha_scales_the_laplacian_term` | 1 | α scales edge response | PASSED |
| SHP-07 | `test_laplacian_connectivity_4_and_8_differ_on_an_impulse` | 1 | 4 vs 8 differ | PASSED |
| SHP-08 | `test_laplacian_rejects_invalid_connectivity` | 5 | 3, 0, 5, string, None | PASSED |
| SHP-09 | `test_laplacian_rejects_invalid_alpha` | 6 | ≤0, NaN, ±inf, bool | PASSED |
| SHP-10 | `test_unsharp_masking_matches_reference` | 3 | Amount/kernel variants vs reference | PASSED |
| SHP-11 | `test_unsharp_masking_constant_image_is_unchanged` | 1 | Constant 100 exact | PASSED |
| SHP-12 | `test_unsharp_masking_constant_image_quantisation_is_at_most_one_level` | 1 | ±1 tolerance (BUG-14) | PASSED |
| SHP-13 | `test_unsharp_masking_amount_increases_deviation` | 1 | Larger amount → more sharpening | PASSED |
| SHP-14 | `test_unsharp_masking_rejects_invalid_amount` | 6 | ≤0, NaN, ±inf, bool | PASSED |
| SHP-15 | `test_unsharp_masking_rejects_invalid_kernel_size` | 6 | Even/zero/negative | PASSED |
| SHP-16 | `test_unsharp_masking_rejects_invalid_sigma` | 6 | ≤0, NaN, ±inf | PASSED |
| SHP-17 | `test_high_boost_matches_reference` | 3 | A·I − blur vs reference | PASSED |
| SHP-18 | `test_high_boost_constant_image_follows_A_times_I_minus_blur` | 1 | Constant follows formula | PASSED |
| SHP-19 | `test_high_boost_with_boost_one_is_original_minus_blurred` | 1 | A=1 edge case | PASSED |
| SHP-20 | `test_high_boost_rejects_invalid_boost` | 6 | <1, NaN, ±inf, bool | PASSED |
| SHP-21 | `test_high_boost_rejects_invalid_kernel_size` | 6 | Even/zero/negative | PASSED |
| SHP-22 | `test_high_boost_rejects_invalid_sigma` | 6 | ≤0, NaN, ±inf | PASSED |
| SHP-23 | `test_sobel_matches_reference_on_a_vertical_edge` | 1 | Sobel reference | PASSED |
| SHP-24 | `test_prewitt_matches_reference_on_a_vertical_edge` | 1 | Prewitt reference | PASSED |
| SHP-25 | `test_sobel_and_prewitt_constant_image_is_unchanged` | 1 | Constant image unchanged | PASSED |
| SHP-26 | `test_sobel_and_prewitt_respond_to_edges` | 1 | Edge response positive | PASSED |
| SHP-27 | `test_gradient_sharpening_rejects_invalid_strength` | 12 | ≤0, NaN, ±inf, bool | PASSED |
| SHP-28 | `test_gradient_sharpening_strength_scales_result` | 2 | Strength scales response | PASSED |

---

## 6. Noise and denoising — `tests/test_noise.py` (22 cases)

| ID | Test | Cases | Purpose / expected | Status |
|---|---|---:|---|---|
| NOI-01 | `test_salt_pepper_known_sequence_is_reproducible` | 1 | Exact RNG call sequence reproduced | PASSED |
| NOI-02 | `test_salt_pepper_is_deterministic_for_a_fixed_seed` | 1 | Same seed → same output | PASSED |
| NOI-03 | `test_salt_pepper_preserves_shape_dtype_and_input` | 1 | Shape/dtype/input preserved | PASSED |
| NOI-04 | `test_salt_pepper_amount_zero_is_identity` | 1 | amount=0 → identity | PASSED |
| NOI-05 | `test_salt_pepper_amount_one_replaces_every_pixel` | 1 | amount=1 → all 0/255 | PASSED |
| NOI-06 | `test_salt_pepper_fraction_is_close_to_amount_for_a_large_image` | 1 | Empirical fraction ≈ amount | PASSED |
| NOI-07 | `test_salt_pepper_rgb_changes_whole_pixels_not_individual_channels` | 1 | Whole RGB pixel set to 0/255 | PASSED |
| NOI-08 | `test_gaussian_noise_known_sequence_is_reproducible` | 1 | Exact seeded output | PASSED |
| NOI-09 | `test_gaussian_noise_parameters_shift_the_output` | 1 | Mean/sigma affect output | PASSED |
| NOI-10 | `test_gaussian_noise_clips_to_uint8_range` | 1 | Output within 0..255 | PASSED |
| NOI-11 | `test_gaussian_noise_statistics_match_requested_sigma` | 1 | Empirical std ≈ sigma | PASSED |
| NOI-12 | `test_gaussian_noise_preserves_shape_dtype_and_input` | 1 | Shape/dtype/input preserved | PASSED |
| NOI-13 | `test_speckle_noise_known_sequence_is_reproducible` | 1 | Exact seeded output | PASSED |
| NOI-14 | `test_speckle_noise_zero_image_remains_zero` | 1 | Multiplicative: 0 stays 0 | PASSED |
| NOI-15 | `test_speckle_noise_sigma_zero_is_identity` | 1 | sigma=0 → identity | PASSED |
| NOI-16 | `test_speckle_noise_scales_with_pixel_intensity` | 1 | Bright pixels vary more | PASSED |
| NOI-17 | `test_speckle_noise_preserves_shape_dtype_and_input` | 1 | Shape/dtype/input preserved | PASSED |
| NOI-18 | `test_bilateral_filter_constant_image_is_unchanged` | 1 | Constant image identity | PASSED |
| NOI-19 | `test_bilateral_filter_preserves_shape_dtype_and_input` | 1 | Shape/dtype/input preserved | PASSED |
| NOI-20 | `test_bilateral_filter_preserves_a_step_edge` | 1 | Edge contrast retained | PASSED |
| NOI-21 | `test_bilateral_filter_reduces_gaussian_noise` | 1 | MAE decreased after filtering | PASSED |
| NOI-22 | `test_bilateral_filter_small_image` | 1 | Small image handled | PASSED |

---

## 7. Pipeline — `tests/test_pipeline.py` (19 cases)

| ID | Test | Cases | Purpose / expected | Status |
|---|---|---:|---|---|
| PIP-01 | `test_initial_state_is_empty` | 1 | No image, no undo/redo | PASSED |
| PIP-02 | `test_load_copies_image_and_clears_history` | 1 | Copy-on-load, history cleared | PASSED |
| PIP-03 | `test_load_resets_previous_history` | 1 | Reload clears stacks | PASSED |
| PIP-04 | `test_apply_returns_result_and_records_history` | 1 | Result/history/original correct | PASSED |
| PIP-05 | `test_apply_uses_function_name_when_step_name_missing` | 1 | History defaults to function name | PASSED |
| PIP-06 | `test_apply_forwards_positional_and_keyword_arguments` | 1 | Args forwarded | PASSED |
| PIP-07 | `test_apply_does_not_mutate_caller_image` | 1 | Caller array unchanged | PASSED |
| PIP-08 | `test_apply_protects_current_from_function_mutation` | 1 | Undo restores pre-call state | PASSED |
| PIP-09 | `test_apply_clips_and_casts_non_uint8_result` | 1 | Non-uint8 clipped/cast | PASSED |
| PIP-10 | `test_apply_rejects_non_ndarray_without_changing_state` | 1 | `TypeError`, state intact | PASSED |
| PIP-11 | `test_apply_rejects_shape_change_without_changing_state` | 1 | `ValueError`, state intact | PASSED |
| PIP-12 | `test_apply_exception_leaves_state_unchanged` | 1 | Exception leaves state intact | PASSED |
| PIP-13 | `test_undo_redo_sequence` | 1 | A→B→C→B→A exact | PASSED |
| PIP-14 | `test_undo_redo_with_empty_stack_is_noop` | 1 | No-op on empty stacks | PASSED |
| PIP-15 | `test_new_apply_after_undo_clears_redo` | 1 | Redo cleared | PASSED |
| PIP-16 | `test_reset_restores_original_and_clears_history` | 1 | Reset restores, undoable | PASSED |
| PIP-17 | `test_undo_after_reset_restores_pre_reset_state` | 1 | Reset is undoable | PASSED |
| PIP-18 | `test_reset_twice_keeps_original` | 1 | Idempotent reset | PASSED |
| PIP-19 | `test_history_is_a_copy_in_undo_entries` | 1 | History copies isolated | PASSED |

---

## 8. Image I/O — `tests/test_image_io.py` (13 cases)

| ID | Test | Cases | Purpose / expected | Status |
|---|---|---:|---|---|
| IO-01 | `test_rgb_png_roundtrip_is_lossless` | 1 | Exact RGB PNG roundtrip | PASSED |
| IO-02 | `test_grayscale_png_roundtrip_is_lossless` | 1 | Exact gray PNG roundtrip | PASSED |
| IO-03 | `test_save_converts_rgb_to_opencv_bgr` | 1 | File is BGR | PASSED |
| IO-04 | `test_load_converts_bgr_file_to_rgb` | 1 | Loaded as RGB | PASSED |
| IO-05 | `test_rgba_load_drops_alpha_channel` | 1 | Alpha dropped | PASSED |
| IO-06 | `test_load_missing_file_raises_value_error` | 1 | Missing file → `ValueError` | PASSED |
| IO-07 | `test_save_to_missing_directory_raises_os_error` | 1 | Bad directory → `OSError` | PASSED |
| IO-08 | `test_get_image_info_grayscale` | 1 | Metadata for gray | PASSED |
| IO-09 | `test_get_image_info_rgb` | 1 | Metadata for RGB | PASSED |
| IO-10 | `test_to_ctk_image_downscales_and_preserves_aspect_ratio` | 1 | Downscale only | PASSED |
| IO-11 | `test_to_ctk_image_does_not_upscale_small_images` | 1 | Never upscales (BUG-04 root) | PASSED |
| IO-12 | `test_to_ctk_image_supports_grayscale` | 1 | Gray CTkImage | PASSED |
| IO-13 | `test_to_ctk_image_minimum_size_is_one_pixel` | 1 | Minimum 1×1 | PASSED |

---

## 9. GUI shell — `tests/test_gui.py` (15 cases)

| ID | Test | Cases | Purpose / expected | Status |
|---|---|---:|---|---|
| GUI-01 | `test_app_startup` | 1 | Real app title/state/buttons | PASSED |
| GUI-02 | `test_open_image_loads_real_file` | 1 | Real PNG loads into pipeline/viewer | PASSED |
| GUI-03 | `test_open_invalid_image_reports_error` | 1 | Error dialog, no state | PASSED |
| GUI-04 | `test_cancelled_open_does_nothing` | 1 | Cancel is a no-op | PASSED |
| GUI-05 | `test_save_image_writes_processed_array` | 1 | File equals current array | PASSED |
| GUI-06 | `test_save_without_image_does_not_open_dialog` | 1 | Silent return | PASSED |
| GUI-07 | `test_apply_operation_undo_redo` | 1 | Adapter + history/status/buttons | PASSED |
| GUI-08 | `test_apply_slicing_operation_through_pipeline` | 1 | Threshold via adapter | PASSED |
| GUI-09 | `test_reset_restores_original` | 1 | Reset restores original | PASSED |
| GUI-10 | `test_theme_toggle` | 1 | Dark/light toggle | PASSED |
| GUI-11 | `test_viewer_zoom_limits_and_fit` | 1 | 0.2/4.0 limits and fit | PASSED |
| GUI-12 | `test_viewer_renders_and_clears_images` | 1 | Render and clear | PASSED |
| GUI-13 | `test_viewer_can_render_clear_and_render_again` | 1 | Regression: no Tcl image error | PASSED |
| GUI-14 | `test_mount_control_panel_replaces_placeholder` | 1 | Panel mount replaces placeholder | PASSED |
| GUI-15 | `test_viewer_zoom_above_100_percent_enlarges_image` | 1 | Zoom >100% should enlarge | **XFAIL** (BUG-04) |

---

## 10. GUI panels — `tests/test_gui_panels.py` (10 cases)

| ID | Test | Cases | Purpose / expected | Status |
|---|---|---:|---|---|
| PAN-01 | `test_control_panel_has_all_documented_tabs` | 1 | Five documented tabs exist | PASSED |
| PAN-02 | `test_control_panel_applies_intensity_through_pipeline` | 1 | Negative routed via pipeline | PASSED |
| PAN-03 | `test_control_panel_applies_smoothing_with_selected_kernel` | 1 | Kernel menu honoured | PASSED |
| PAN-04 | `test_control_panel_applies_histogram_equalization` | 1 | Equalization button works | PASSED |
| PAN-05 | `test_control_panel_invalid_operation_does_not_change_pipeline` | 1 | Failure leaves state intact | PASSED |
| PAN-06 | `test_histogram_panel_draws_original_and_processed` | 1 | Two histograms drawn | PASSED |
| PAN-07 | `test_histogram_panel_clears_to_no_image` | 1 | Empty state | PASSED |
| PAN-08 | `test_histogram_panel_luminance_matches_bt601_rounding` | 1 | BT.601 rounding | PASSED |
| PAN-09 | `test_histogram_panel_updates_after_pipeline_operation` | 1 | Live update | PASSED |
| PAN-10 | `test_histogram_panel_update_images_alias` | 1 | Public update alias | PASSED |

---

## 11. Integration — `tests/test_integration.py` (11 cases)

| ID | Test | Cases | Path / expected | Status |
|---|---|---:|---|---|
| ITG-01 | `test_pipeline_with_intensity_negative_and_undo` | 1 | Pipeline + negative, exact undo/redo | PASSED |
| ITG-02 | `test_pipeline_with_slicing_threshold_and_undo` | 1 | Pipeline + threshold, exact undo/redo | PASSED |
| ITG-03 | `test_pipeline_chains_three_implemented_operations` | 1 | Three-step chain and undo | PASSED |
| ITG-04 | `test_pipeline_preserves_rgb_shape_through_intensity_and_slicing` | 1 | RGB shape/dtype preserved | PASSED |
| ITG-05 | `test_pipeline_rejects_shape_changing_algorithm` | 1 | Shape change rejected | PASSED |
| ITG-06 | `test_file_io_pipeline_save_reload_roundtrip` | 1 | I/O→pipeline→save→reload exact | PASSED |
| ITG-07 | `test_all_implemented_algorithms_do_not_mutate_inputs` | 1 | All algorithms keep inputs intact | PASSED |
| ITG-08 | `test_pipeline_chains_all_implemented_modules` | 1 | Chain across all six modules | PASSED |
| ITG-09 | `test_pipeline_preserves_rgb_shape_through_new_modules` | 1 | New modules preserve RGB | PASSED |
| ITG-10 | `test_gui_adapter_chains_real_algorithms` | 1 | GUI→pipeline→algorithms→viewer | PASSED |
| ITG-11 | `test_application_mainloop_startup_and_clean_shutdown` | 1 | Subprocess mainloop, clean exit | PASSED |

---

## 12. Independent mathematical verification — `tests/test_math_verification.py` (32 cases)

| ID | Test | Cases | Independent check | Status |
|---|---|---:|---|---|
| MTH-01 | `test_negative_formula_exhaustive` | 1 | All 0..255 `255-r` | PASSED |
| MTH-02 | `test_log_formula_exhaustive` | 1 | All 0..255 `c·ln(1+r)` | PASSED |
| MTH-03 | `test_gamma_formula_exhaustive` | 5 | All 0..255, five γ values | PASSED |
| MTH-04 | `test_contrast_stretch_matches_reference` | 1 | All 0..255 piecewise reference | PASSED |
| MTH-05 | `test_bit_plane_extraction_exhaustive` | 1 | All values × 8 planes | PASSED |
| MTH-06 | `test_bit_plane_reconstruction_exhaustive` | 1 | All values × subsets | PASSED |
| MTH-07 | `test_otsu_matches_brute_force` | 3 | Bimodal/ramp/uniform vs loop search | PASSED |
| MTH-08 | `test_otsu_matches_brute_force_on_random_images` | 1 | 20 seeded images | PASSED |
| MTH-09 | `test_adaptive_threshold_matches_naive_integral_image` | 4 | Blocks 3/5/7/11 vs naive loops | PASSED |
| MTH-10 | `test_global_threshold_truth_table` | 1 | T=0,1,127,128,254,255 | PASSED |
| MTH-11 | `test_intensity_slice_truth_table` | 1 | Bands × modes over 0..255 | PASSED |
| MTH-12 | `test_histogram_equalization_matches_reference_exhaustively` | 1 | CDF-min LUT loop reference | PASSED |
| MTH-13 | `test_histogram_matching_matches_reference_on_random_images` | 1 | CDF matching loop reference | PASSED |
| MTH-14 | `test_clahe_single_tile_matches_global_equalization` | 1 | 1 tile unclipped = equalization | PASSED |
| MTH-15 | `test_smoothing_filters_match_reference` | 6 | Five filters × padding vs loops | PASSED |
| MTH-16 | `test_gaussian_kernels_match_binomial_definition` | 1 | Kernel equals binomial/pascal | PASSED |
| MTH-17 | `test_laplacian_and_unsharp_match_reference_on_impulse` | 1 | Impulse response vs loops | PASSED |
| MTH-18 | `test_sobel_sharpening_matches_reference_on_vertical_edge` | 1 | Sobel gradient vs loops | PASSED |

---

## 13. Not-tested items

| Item | Reason | Status |
|---|---|---|
| 16-bit image fidelity | Loader truncates modulo 256 (BUG-05); project contract is 8-bit | **NOT TESTED** as a supported feature |
| Exact photographic RGB complement | Luminance-only design clips saturated colours (BUG-06) | **NOT TESTED** as an exact identity; limitation documented |
| CLAHE constant-image identity | Fails (BUG-13); recorded as strict xfail | **XFAIL** |
| Zoom above 100% enlargement | Fails (BUG-04); strict xfail | **XFAIL** |
| Exact OpenCV bilateral numerics | Version-defined; property tests used instead | **NOT TESTED** for exact arrays |
| 4-channel `save_image` | Unhandled (BUG-11) | **NOT TESTED** as a supported path |

No expected value in this document is invented for an untested or unimplemented
feature.
