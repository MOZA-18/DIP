# Demo Scenarios — DIP Project (Module 10)

**Date:** 2026-12-06  
**Script:** `docs/demo/demo.py`  
**Actual log:** `docs/demo/examples/demo-output.txt`  
**Console capture:** `docs/demo/examples/demo-console.txt`

Every scenario below was executed against the real implementation. The values
quoted are copied from the generated log, not written by hand.

---

## Scenario 1 — Grayscale intensity transforms (Member 4)

**Input:** deterministic `256×256` grayscale image with a full 0..255 horizontal
ramp plus dark (`30`) and bright (`230`) blocks.

**Operations and actual output statistics:**

| Operation | Output file | min | max | mean |
|---|---|---:|---:|---:|
| Negative | `gray_negative.png` | 0 | 255 | 127.40 |
| Log | `gray_log.png` | 0 | 255 | 206.23 |
| Gamma 0.5 | `gray_gamma_0_5.png` | 0 | 255 | 166.91 |
| Gamma 2.0 | `gray_gamma_2_0.png` | 0 | 255 | 90.16 |
| Contrast stretch (50,200,30,220) | `gray_contrast_stretch.png` | 0 | 255 | 127.01 |

**Formula probe** on `[0, 64, 128, 192, 255]`:

```text
negative   = [[255, 191, 127, 63, 0]]
log        = [[0, 191, 223, 242, 255]]
gamma(0.5) = [[0, 127, 180, 221, 255]]
gamma(2.0) = [[0, 16, 64, 144, 255]]
```

**Checks:** endpoints are preserved; gamma < 1 raises the mean; gamma > 1 lowers
it; negative is an involution. Full mathematical verification is in
`docs/math/mathematical-verification.md`.

---

## Scenario 2 — RGB luminance handling and its limitation

**Input:** deterministic `256×256` RGB image with gradients and saturated red,
green, blue and white blocks.

**Operations:** `negative` and `gamma(0.5)` via the luminance-only path.

| Operation | Output file | min | max | mean |
|---|---|---:|---:|---:|
| RGB negative | `rgb_negative.png` | 0 | 255 | 121.46 |
| RGB gamma 0.5 | `rgb_gamma_0_5.png` | 44 | 255 | 166.84 |

**Actual luminance statistics for RGB negative:**

```text
mean Y_in           = 128.335
mean Y_out          = 124.158
mean(Y_in + Y_out)  = 252.492
```

The mean is close to 255 because most pixels are neutral or near-neutral, but
saturated blocks deviate. The per-pixel evidence is in
`docs/math/examples.md` Example 5:

```text
(255,0,0)  -> (255,103,103)   Y_in + Y_out = 224.693
(0,255,0)  -> (0,211,0)       Y_in + Y_out = 273.542
(0,0,255)  -> (197,197,255)   Y_in + Y_out = 232.682
(128,128,128) -> (127,127,127) Y_in + Y_out = 255.000
```

**Interpretation:** this is the documented luminance-only design (README
Rule 4). It is not an exact per-channel photographic negative for saturated
colours because the YCrCb→RGB reconstruction is clipped to the RGB gamut. This
is a limitation, not a hidden bug.

---

## Scenario 3 — Slicing, bit planes and thresholding (Member 5)

**Inputs:** the grayscale image above and a `128×128` bimodal image with values
`30` (background) and `220` (central square).

**Operations and actual output statistics:**

| Operation | Output file | min | max | mean |
|---|---|---:|---:|---:|
| Intensity slice [80,160], binary | `slice_binary_80_160.png` | 0 | 255 | 61.70 |
| Intensity slice [80,160], preserve | `slice_preserve_80_160.png` | 0 | 255 | 160.03 |
| Bit plane 7 (MSB) | `bitplane_7.png` | 0 | 255 | 127.50 |
| Bit plane 5 | `bitplane_5.png` | 0 | 255 | 127.50 |
| Reconstruct planes 7,6,5 | `reconstruct_7_6_5.png` | 0 | 224 | 111.69 |
| Global threshold 127 | `global_threshold_127.png` | 0 | 255 | 127.50 |
| Adaptive threshold (11, c=2) | `adaptive_threshold.png` | 0 | 255 | 243.81 |
| Otsu on gradient image | `otsu_gray.png` | 0 | 255 | 127.50 |
| Otsu on bimodal image | `otsu_bimodal.png` | 0 | 255 | 63.75 |

**Bit-plane identity check** on `181 = 10110101₂`:

```text
bits (k=0..7)     = [1, 0, 1, 0, 1, 1, 0, 1]
reconstruct [7,5] = 160
reconstruct all   = 181
```

**Checks:** binary slicing produces only 0/255; preserve mode keeps outside
pixels; bit-plane reconstruction with all planes is the identity; Otsu on the
bimodal image separates the two levels. The adaptive threshold is computed with
an integral image and matches a naive reference in the test suite.

---

## Scenario 4 — Pipeline chaining, undo, redo and reset (Member 1)

**Input:** the grayscale image.

**Actual state transitions:**

```text
load:               history=[]                                                can_undo=False
apply gamma(0.5):   history=['gamma(0.5)']
apply threshold:    history=['gamma(0.5)', 'global_threshold(127)']            unique=[0, 255]
apply negative:     history=['gamma(0.5)', 'global_threshold(127)', 'negative']
undo:               history=['gamma(0.5)', 'global_threshold(127)']            unique=[0, 255]
undo:               history=['gamma(0.5)']
redo:               history=['gamma(0.5)', 'global_threshold(127)']            unique=[0, 255]
reset:              history=[]                                                equals_original=True
```

**Checks:** history order matches application order; undo/redo restore exact
previous states; reset restores the original and clears history. The reset
itself is undoable (verified in `tests/test_pipeline.py`).

---

## Scenario 5 — Real file I/O roundtrip (Member 1)

**Steps:** apply `gamma(0.5)` to the RGB image, save as PNG, reload, compare.

**Actual output:**

```text
saved: docs\demo\examples\outputs\io_roundtrip.png
reloaded shape=(256, 256, 3) dtype=uint8
exact roundtrip: True
info: {'width': 256, 'height': 256, 'channels': 3, 'mode': 'RGB', 'dtype': 'uint8'}
```

**Checks:** RGB→BGR on save and BGR→RGB on load are consistent; the 8-bit PNG
roundtrip is lossless; shape/dtype/metadata are correct.

---

## Scenario 6 — GUI shell (manual, not part of the automated script)

The automated demo does not open a window. The GUI shell is exercised separately
by `tests/test_gui.py` and `tests/test_integration.py`, and can be started
manually:

```bash
python main.py
```

**Implemented actions:** Open, Save, Reset, Undo, Redo, theme toggle, zoom
controls, fit, viewer render/clear.

**Not available:** algorithm tabs, sliders, Apply buttons and live histograms.
`src/gui/control_panel.py` and `src/gui/histogram_panel.py` are 0 bytes; the
window shows placeholders. See `docs/qa/bug-report.md` BUG-01.

**Known viewer defect:** zoom above 100% changes the label but does not enlarge
the image because `to_ctk_image` caps the scale at `1.0` (BUG-04; xfail test).

---

## Reproducibility evidence

The demo was run twice in the QA environment. All 33 generated output files had
identical SHA-256 hashes on both runs, and `demo-output.txt` was byte-identical.
No random seed, network access or external dataset is used.

```text
REPRODUCIBLE: all output hashes identical across two runs (33 files)
REPRODUCIBLE: demo-output.txt identical across runs
```

To repeat:

```bash
python docs/demo/demo.py
```

The script regenerates `examples/inputs/`, `examples/outputs/` and
`examples/demo-output.txt` in place.

---

## Scenario status summary

| Scenario | Area | Status |
|---|---|---|
| 1 | Grayscale intensity | PASSED (executed) |
| 2 | RGB luminance + limitation | PASSED with documented gamut limitation |
| 3 | Slicing/bit planes/thresholds | PASSED (executed) |
| 4 | Pipeline undo/redo/reset | PASSED (executed) |
| 5 | File I/O roundtrip | PASSED (executed) |
| 6 | GUI shell | PARTIAL — shell works; controls/histograms not implemented |
| — | Histogram, smoothing, sharpening, noise | NOT IMPLEMENTED — not demonstrated |
