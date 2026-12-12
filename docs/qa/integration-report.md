# Integration Report — DIP Project (Module 10)

**Date:** 2026-12-12
**Branch:** `feat/member10-qa`
**Scope:** integration paths that exist in the current working tree.

---

## 1. Integration map

```text
                    ┌─────────────────────────────────────┐
                    │  src/gui/app.py                     │
                    │  DIPStudioApp                       │
                    │  Open / Save / Reset / Undo / Redo  │
                    │  Theme / apply_operation adapter     │
                    └──────────┬──────────────────────────┘
                               │
        ┌──────────────────────┼───────────────────────────┐
        │                      │                           │
        ▼                      ▼                           ▼
┌──────────────────┐  ┌───────────────────┐   ┌──────────────────────┐
│ src/core/        │  │ ImageViewer       │   │ ControlPanel         │
│ image_io.py      │  │ render/clear/zoom │   │ 5 tabs + Apply       │
└────────┬─────────┘  └─────────┬─────────┘   └──────────┬───────────┘
         │                      │                        │
         ▼                      │                        ▼
┌──────────────────┐            │              ┌──────────────────────┐
│ ImagePipeline    │◄───────────┘              │ HistogramPanel       │
│ load/apply/undo/ │                           │ live before/after    │
│ redo/reset       │                           └──────────────────────┘
└────────┬─────────┘
         │
   ┌─────┴───────────────────────────────────────────────────────────┐
   │                       │            │            │              │
   ▼                       ▼            ▼            ▼              ▼
┌───────────┐  ┌──────────────┐  ┌───────────┐  ┌───────────┐  ┌─────────┐
│ intensity │  │ slicing      │  │ histogram │  │ smoothing │  │ noise   │
└───────────┘  └──────────────┘  └───────────┘  └───────────┘  └─────────┘
                                                   │
                                                   ▼
                                            ┌───────────┐
                                            │ sharpening│
                                            └───────────┘
```

All modules in the diagram are implemented in the working tree.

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

**Expected/actual:** reloaded array equals the processed array exactly and equals
`intensity.negative(original)`. **PASSED.**

**Contract verified:** RGB channel order is consistent across save/load; the
pipeline does not mutate the loaded source; output is `uint8` and same shape.

### 2.2 Pipeline → all six algorithm modules

**Tests:**
* `test_pipeline_with_intensity_negative_and_undo`
* `test_pipeline_with_slicing_threshold_and_undo`
* `test_pipeline_chains_three_implemented_operations`
* `test_pipeline_chains_all_implemented_modules`
* `test_pipeline_preserves_rgb_shape_through_new_modules`

**Verified:**
* `gamma → global_threshold → negative` executes in order, records the step
  names, and undoes back to the original.
* A chain that includes intensity, slicing, histogram, smoothing, sharpening and
  noise executes in order and preserves shape/dtype.
* Every operation is applied to a copy; caller arrays remain unchanged.

**PASSED.**

### 2.3 GUI → pipeline → algorithms → viewer / histograms / status

**Tests:**
* `tests/test_gui.py::test_apply_operation_undo_redo`
* `tests/test_gui.py::test_apply_slicing_operation_through_pipeline`
* `tests/test_gui_panels.py::test_control_panel_applies_intensity_through_pipeline`
* `tests/test_gui_panels.py::test_control_panel_applies_smoothing_with_selected_kernel`
* `tests/test_gui_panels.py::test_control_panel_applies_histogram_equalization`
* `tests/test_gui_panels.py::test_histogram_panel_updates_after_pipeline_operation`
* `tests/test_integration.py::test_gui_adapter_chains_real_algorithms`

**Verified:**
* `DIPStudioApp.open_image` loads a real PNG and populates the pipeline and both
  viewer panels.
* The control panel’s Apply buttons route the selected algorithm and parameters
  through `DIPStudioApp.apply_operation` → `ImagePipeline.apply`.
* After an apply, the viewer, status bar and both histograms refresh.
* Undo/redo restores exact arrays and history.
* Save writes the current processed array; reload matches.
* Reset restores the original and clears history.

**PASSED.**

### 2.4 Control-panel failure handling

**Test:**
`test_control_panel_invalid_operation_does_not_change_pipeline`

**Verified:** an invalid operation raises in the panel callback path but leaves
the pipeline image and history unchanged.

**PASSED.**

### 2.5 Application startup and shutdown

**Test:** `tests/test_integration.py::test_application_mainloop_startup_and_clean_shutdown`

A subprocess creates a real `DIPStudioApp`, enters `mainloop()`, schedules
`destroy()`, exits with code 0 and prints `STARTUP_OK`.

**PASSED.**

### 2.6 Error handling across boundaries

**Tests:**
* `test_open_invalid_image_reports_error` — missing file → `ValueError` caught by
  the GUI, error dialog, no pipeline state.
* `test_save_to_missing_directory_raises_os_error` — `cv2.imwrite` failure →
  `OSError`.
* `test_pipeline_rejects_shape_changing_algorithm` — shape change rejected
  before state is committed.
* `test_apply_exception_leaves_state_unchanged` — algorithm exception leaves
  image/history intact.

**PASSED.**

---

## 3. Interface contracts verified

| Contract | Evidence |
|---|---|
| Algorithm input is `np.ndarray` `uint8`, shape `(H,W)` or `(H,W,3)` | Validation tests in every module |
| Algorithm output has the same shape and `uint8` dtype | Shape/dtype tests + integration chains |
| Algorithms do not mutate inputs | `test_all_implemented_algorithms_do_not_mutate_inputs` |
| Pipeline rejects non-array results | `test_apply_rejects_non_ndarray_without_changing_state` |
| Pipeline rejects shape changes | `test_apply_rejects_shape_change_without_changing_state` |
| Pipeline clips/casts non-uint8 results | `test_apply_clips_and_casts_non_uint8_result` |
| Undo/redo history is consistent | `test_undo_redo_sequence`, `test_new_apply_after_undo_clears_redo` |
| `image_io` uses RGB externally, BGR for OpenCV files | `test_save_converts_rgb_to_opencv_bgr`, `test_load_converts_bgr_file_to_rgb` |
| GUI adapter uses the same pipeline | `test_apply_operation_undo_redo`, `test_gui_adapter_chains_real_algorithms` |
| Control panel only delegates; no algorithm code in the UI | `src/gui/control_panel.py` imports algorithms lazily and calls `apply_operation` |
| Histogram panel uses BT.601 rounded luminance | `test_histogram_panel_luminance_matches_bt601_rounding` |

---

## 4. Unavailable / partially integrated paths

| Path | Status | Note |
|---|---|---|
| Histogram matching / CLAHE on the Histogram tab | PARTIAL | Algorithms work and are tested; the tab exposes global equalization only |
| Zoom above 100% rendering | DEFECT | BUG-04; label changes but image does not enlarge |
| 16-bit file input through the GUI | NOT SUPPORTED | BUG-05; loader truncates modulo 256 |
| 4-channel save through the public API | NOT SUPPORTED | BUG-11 |
| Exact OpenCV bilateral numerics | NOT CLAIMED | Property-based tests only |

No fake control panel, hardcoded result or precomputed histogram is used to make
a path appear functional.

---

## 5. Integration defects

### 5.1 Fixed: viewer clear/render Tk image error (BUG-03)

Render → `clear()` → render raised
`TclError: image "pyimage1" doesn't exist`. Fixed in `ImageViewer._render_images`
by clearing the underlying Tk label image and keeping the old `CTkImage` alive
until the label switches. Regression test
`test_viewer_can_render_clear_and_render_again` passes three cycles.

### 5.2 Open: zoom above 100% (BUG-04)

`to_ctk_image` caps scale at 1.0, so the viewer’s 1.25×–4× zoom range does not
enlarge the image. Documented as a strict xfail.

### 5.3 Open: RGB gamut clipping (BUG-06)

The path “intensity transform → RGB output” is correct for neutral pixels but is
not an exact luminance inversion for saturated primaries because YCrCb→RGB
clipping changes the actual luminance. Documented in `docs/math/`.

### 5.4 Open: CLAHE on uniform regions (BUG-13)

CLAHE can blow a constant region to 255. The algorithm-level test is a strict
xfail; the GUI path therefore inherits the defect.

---

## 6. Data consistency checks

| Check | Result |
|---|---|
| RGB→file→RGB roundtrip | Exact for PNG |
| Grayscale→file→grayscale | Exact for PNG |
| RGB→BGR file convention | Verified with OpenCV |
| Pipeline original vs current | Independent copies; undo restores exact arrays |
| History ordering | Matches application order; undo/redo consistent |
| Shape/dtype across all-module chain | Preserved |
| Histogram panel luminance | Matches `rint(0.299R + 0.587G + 0.114B)` |
| Control-panel parameter forwarding | Kernel/amount/region values reach the algorithm |

---

## 7. Integration conclusion

Every implemented module integrates with the pipeline and with the GUI. The
end-to-end workflow — open a file, adjust controls, apply any of the six
algorithm families, see the viewer and histograms update, undo/redo, save — is
exercised by the automated tests. The known integration defects (BUG-04,
BUG-13) are isolated rendering/algorithm edge cases and are documented rather
than hidden. Integration coverage is **11 dedicated tests plus the GUI and panel
tests**, all executed successfully in this cycle.
