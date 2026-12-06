# Integration Report — DIP Project (Module 10)

**Date:** 2026-12-06  
**Branch:** `qa/module-10`  
**Scope:** only integration paths that actually exist after merging `origin/dev`
into the QA branch.

---

## 1. Implemented integration map

```text
                    ┌─────────────────────────────┐
                    │  src/gui/app.py             │
                    │  DIPStudioApp               │
                    │  Open / Save / Reset /      │
                    │  Undo / Redo / Theme        │
                    └──────────┬──────────────────┘
                               │
             ┌─────────────────┼──────────────────┐
             │                 │                  │
             ▼                 ▼                  ▼
   ┌──────────────────┐ ┌───────────────┐ ┌──────────────────┐
   │ src/core/        │ │ ImageViewer   │ │ placeholders     │
   │ image_io.py      │ │ (render/zoom) │ │ control/histogram│
   └────────┬─────────┘ └───────┬───────┘ │ (NOT IMPLEMENTED)│
            │                   │         └──────────────────┘
            ▼                   │
   ┌──────────────────┐         │
   │ ImagePipeline    │◄────────┘
   │ apply/undo/redo  │
   └────────┬─────────┘
            │
     ┌──────┴───────────────┐
     ▼                      ▼
┌──────────────┐    ┌──────────────┐
│ intensity.py │    │ slicing.py   │
│ (implemented)│    │ (implemented)│
└──────────────┘    └──────────────┘

Empty modules (no integration): histogram.py, smoothing.py, sharpening.py,
noise.py, control_panel.py, histogram_panel.py.
```

---

## 2. Integration paths tested

### 2.1 Image I/O → pipeline → algorithm → save → reload

**Test:** `tests/test_integration.py::test_file_io_pipeline_save_reload_roundtrip`

**Steps:**
1. Save a synthetic RGB PNG with `image_io.save_image`.
2. Load it with `image_io.load_image` (BGR→RGB).
3. `ImagePipeline.load` the array.
4. Apply `intensity.negative` through the pipeline.
5. Save the result.
6. Reload and compare.

**Expected/actual:** reloaded array equals the processed array exactly; equals
`intensity.negative(original)`. **PASSED.**

**Contract verified:** RGB channel order is consistent across save/load; the
pipeline does not mutate the loaded source; output is `uint8` and same shape.

### 2.2 Pipeline → intensity/slicing chaining

**Tests:**
* `test_pipeline_with_intensity_negative_and_undo`
* `test_pipeline_with_slicing_threshold_and_undo`
* `test_pipeline_chains_three_implemented_operations`
* `test_pipeline_preserves_rgb_shape_through_intensity_and_slicing`

**Verified:**
* `gamma → global_threshold → negative` executes in order, records
  `["gamma", "threshold", "negative"]`, and undoes back to the original.
* Ten implemented operations in sequence preserve `(H, W, 3)` and `uint8`.
* Each operation is applied to a copy; caller arrays remain unchanged.

**PASSED.**

### 2.3 GUI → pipeline → algorithms → viewer/status

**Tests:**
* `tests/test_gui.py::test_apply_operation_undo_redo`
* `tests/test_gui.py::test_apply_slicing_operation_through_pipeline`
* `tests/test_integration.py::test_gui_adapter_chains_real_algorithms`
* `tests/test_gui.py::test_open_image_loads_real_file`
* `tests/test_gui.py::test_save_image_writes_processed_array`

**Verified:**
* `DIPStudioApp.open_image` loads a real PNG and populates the pipeline and both
  viewer panels.
* `DIPStudioApp.apply_operation` runs a real algorithm through `ImagePipeline`,
  updates the viewer/status bar, and enables Undo.
* Undo/redo restores exact arrays and history.
* Save writes the current processed array; reload matches.
* Reset restores the original and clears history.

**PASSED.**

### 2.4 Application startup and shutdown

**Test:** `tests/test_integration.py::test_application_mainloop_startup_and_clean_shutdown`

A subprocess creates a real `DIPStudioApp`, enters `mainloop()`, schedules
`destroy()` after 300 ms, exits with code 0 and prints `STARTUP_OK`.

**PASSED.**

### 2.5 Error handling across boundaries

**Tests:**
* `test_open_invalid_image_reports_error` — missing file → `ValueError` caught
  by the GUI, error dialog, no pipeline state.
* `test_save_to_missing_directory_raises_os_error` — `cv2.imwrite` failure →
  `OSError`.
* `test_pipeline_rejects_shape_changing_algorithm` — algorithm shape change is
  rejected before the pipeline state is committed.
* `test_apply_exception_leaves_state_unchanged` — algorithm exception leaves
  image/history intact.

**PASSED.**

---

## 3. Interface contracts verified

| Contract | Evidence |
|---|---|
| Algorithm input is `np.ndarray` `uint8`, shape `(H,W)` or `(H,W,3)` | Validation tests in intensity/slicing |
| Algorithm output has the same shape and `uint8` dtype | Shape/dtype tests + integration chain |
| Algorithms do not mutate inputs | `test_all_implemented_algorithms_do_not_mutate_inputs` |
| Pipeline rejects non-array results | `test_apply_rejects_non_ndarray_without_changing_state` |
| Pipeline rejects shape changes | `test_apply_rejects_shape_change_without_changing_state` |
| Pipeline clips/casts non-uint8 results | `test_apply_clips_and_casts_non_uint8_result` |
| Undo/redo history is consistent | `test_undo_redo_sequence`, `test_new_apply_after_undo_clears_redo` |
| `image_io` uses RGB externally, BGR for OpenCV files | `test_save_converts_rgb_to_opencv_bgr`, `test_load_converts_bgr_file_to_rgb` |
| GUI adapter uses the same pipeline | `test_apply_operation_undo_redo`, `test_gui_adapter_chains_real_algorithms` |

---

## 4. Blocked / unavailable integration paths

| Path | Blocking component | Status |
|---|---|---|
| GUI sliders → intensity/slicing | `control_panel.py` 0 bytes | BLOCKED |
| GUI tabs/apply buttons → pipeline | `control_panel.py` 0 bytes | BLOCKED |
| Live before/after histograms | `histogram_panel.py` 0 bytes | BLOCKED |
| Histogram equalization/matching/CLAHE → GUI | `histogram.py` 0 bytes | NOT IMPLEMENTED |
| Smoothing filters → GUI | `smoothing.py` 0 bytes | NOT IMPLEMENTED |
| Sharpening → GUI | `sharpening.py` 0 bytes | NOT IMPLEMENTED |
| Noise/denoising → GUI | `noise.py` 0 bytes | NOT IMPLEMENTED |
| Full end-to-end GUI demo with parameter sliders | Member 3 + Modules 6–9 | BLOCKED |

No fake control panel or hardcoded outputs were created to make these paths
appear functional.

---

## 5. Integration defects

### 5.1 Fixed: viewer clear/render Tk image error (BUG-03)

**Symptom:** render an image, call `clear()`, render again →
`TclError: image "pyimage1" doesn't exist`.

**Cause:** `ImageViewer._render_images` released the `CTkImage` before the
underlying `tkinter.Label` stopped referencing its `PhotoImage`.
`CTkLabel.configure(image=None)` updates the CTk wrapper but not the underlying
Tk label image option.

**Fix (QA, minimal):**
* clear the underlying label image explicitly before dropping the `CTkImage`;
* keep the old `CTkImage` alive until the label has switched to the new one.

**Regression test:** `test_viewer_can_render_clear_and_render_again` (three
cycles). **PASSED.**

### 5.2 Open: zoom above 100% (BUG-04)

`to_ctk_image` caps scale at 1.0, so the viewer's 1.25×–4× zoom range does not
enlarge the image. Documented as xfail; not fixed because the correct product
behaviour (upscale on explicit zoom vs. never upscale) belongs to Member 2.

### 5.3 Open: RGB gamut clipping (BUG-06)

The integration path “intensity transform → RGB output” is correct for neutral
pixels but not an exact luminance inversion for saturated primaries because the
YCrCb→RGB conversion clips out-of-gamut channels. This is a mathematical/design
limitation, documented in `docs/math/`.

---

## 6. Data consistency checks

| Check | Result |
|---|---|
| RGB→file→RGB roundtrip | Exact for PNG |
| Grayscale→file→grayscale | Exact for PNG |
| RGB→BGR file convention | Verified with OpenCV |
| Pipeline original vs current | Independent copies; undo restores exact arrays |
| History ordering | Matches application order; undo/redo consistent |
| Shape/dtype across 10-operation chain | Preserved |

---

## 7. Integration conclusion

The implemented core, intensity, slicing, I/O and GUI shell integrate correctly
for the tested paths. The application is **not** a complete DIP studio: the
controls/histogram UI and four algorithm modules are missing, so the GUI cannot
invoke any algorithm without Member 3's work. The demo therefore uses the real
pipeline programmatically and demonstrates the GUI shell separately, without
pretending the missing controls exist.
