# Mathematical Verification Report

**Project:** Spatial Domain Image Enhancement Studio  
**Scope:** implemented algorithms only  
**Date:** 2026-12-06  
**Evidence:** `tests/test_math_verification.py`, `tests/test_intensity.py`,
`tests/test_slicing.py`, `docs/math/examples.md`, and the raw independent
recomputation in `docs/math/verification-run.txt`

---

## 1. Verification methodology

Correctness was established by comparing the production code with independent
reference calculations, not by re-running the same code.

| Technique | Used for | Where |
|---|---|---|
| Textbook formula in `float64` | negative, log, gamma, contrast stretch, thresholds, slicing | `tests/test_intensity.py`, `tests/test_slicing.py` |
| Exhaustive enumeration of all 256 `uint8` values | bit planes, reconstruction, point formulas | `tests/test_math_verification.py` |
| Independent brute-force Otsu (loop over 0..255) | Otsu threshold selection | `tests/reference_impl.py`, `tests/test_math_verification.py` |
| Independent naive local-mean loops with edge padding | adaptive threshold / integral image | `tests/reference_impl.py`, `tests/test_math_verification.py` |
| Truth tables | global threshold, intensity slicing | `tests/test_math_verification.py` |
| Fixed-seed random images | Otsu, adaptive threshold | `tests/test_slicing.py`, `tests/test_math_verification.py` |
| Real app / real files | I/O, pipeline, GUI | `tests/test_gui.py`, `tests/test_integration.py`, `tests/test_image_io.py` |

All reference code is in `tests/reference_impl.py` and is **not imported by the
application**.

---

## 2. Verification matrix

| # | Mathematical property | Verification | Result |
|---|---|---|---|
| 1 | Negative `s=255-r` for all `r` | Exhaustive 0..255 | PASSED |
| 2 | Negative is an involution for grayscale | Apply twice | PASSED |
| 3 | Log endpoints `0→0`, `255→255` | Explicit values | PASSED |
| 4 | Log formula `c·ln(1+r)` | All 0..255, error ≤1 | PASSED |
| 5 | Log monotonic and dark-boosting | Ramp + sample values | PASSED |
| 6 | Gamma identity at `γ=1` | All 0..255 | PASSED |
| 7 | Gamma formula for γ=0.1,0.5,1,2,5 | All 0..255, error ≤1 | PASSED |
| 8 | Gamma endpoints fixed | γ=0.25..4 | PASSED |
| 9 | Contrast stretch identity at corners | `r1=0,r2=255,s1=0,s2=255` | PASSED |
| 10 | Contrast piecewise formula | All 0..255 vs reference, error ≤1 | PASSED |
| 11 | Continuity at control points | `r=r1`, `r=r2` | PASSED |
| 12 | Monotonicity | Ramp, all slopes ≥0 | PASSED |
| 13 | Degenerate `r1=0` / `r2=255` | Boundary values | PASSED |
| 14 | BT.601 luminance decisions | RGB primaries, thresholds 29/76/77/149/150 | PASSED |
| 15 | Intensity slicing binary/preserve | Truth table over 0..255, four bands | PASSED |
| 16 | Bit extraction `b_k` | Exhaustive 256×8 | PASSED |
| 17 | Bit reconstruction `f & M` | Exhaustive 256×6 subsets | PASSED |
| 18 | Full-plane reconstruction identity | `P={0..7}` | PASSED |
| 19 | Empty-plane reconstruction zero | `P=∅` | PASSED |
| 20 | Global threshold strict `>` | T=0,1,127,128,254,255 | PASSED |
| 21 | Otsu matches brute force | Bimodal, ramp, uniform | PASSED |
| 22 | Otsu matches brute force on random images | 20 seeded images | PASSED |
| 23 | Adaptive integral image = naive local mean | Blocks 3/5/7/11, random images | PASSED |
| 24 | Adaptive constant-image behaviour | c=0 → all 0; c=1 → all 255 | PASSED |
| 25 | Pipeline undo/redo state consistency | A→B→C→B→A | PASSED |
| 26 | Pipeline shape/dtype contract | 10-operation chain, RGB | PASSED |
| 27 | I/O RGB↔BGR roundtrip | PNG save/load | PASSED |
| 28 | I/O grayscale roundtrip | PNG save/load | PASSED |

**Automated result:** 203 passed, 1 xfailed (known GUI zoom defect), 0 failed,
0 errors. The xfail is not a mathematical failure; see §7.

---

## 3. Numerical accuracy and quantisation

### 3.1 `uint8` cast

The implementation uses:

```python
np.clip(result, 0, 255).astype(np.uint8)
```

For non-negative floating-point results, `astype(uint8)` truncates toward zero.
Therefore the actual value is `floor(ideal)` rather than `round(ideal)`.
Consequences:

* maximum absolute error versus the real-valued formula is `< 1` grey level;
* a value such as `127.5` becomes `127`, not `128`;
* endpoints (0 and 255) are exact for the tested formulas.

Tests use a tolerance of one grey level where a formula produces non-integers.
This is a documented precision policy (BUG-09), not a hidden error.

### 3.2 Float precision

* `intensity.py` uses `np.float32` for normalised values and `float64` for the
  log constant; differences from `float64` references are far below one grey
  level.
* `slicing.py` uses `float32` for BT.601 luminance and `float64` for the Otsu
  histogram and integral image. Randomised tests with fixed seeds confirm the
  same threshold decisions.
* OpenCV's YCrCb conversion uses fixed-point coefficients and rounding; the
  intensity path can differ from an exact float formula by a small amount. This
  does not affect neutral-pixel tests and is dominated by gamut clipping for
  saturated colours.

### 3.3 RGB gamut clipping

The luminance-only RGB path converts `RGB → YCrCb`, changes `Y`, then converts
back and clips to `[0,255]`. For saturated colours, the inverse conversion can
require channel values outside `[0,255]`; clipping changes the actual luminance.

Example (actual program output):

| Input | `Y_in` | Output | `Y_out` | `Y_in+Y_out` |
|---|---:|---|---:|---:|
| (255,0,0) | 76.245 | (255,103,103) | 148.448 | 224.693 |
| (0,255,0) | 149.685 | (0,211,0) | 123.857 | 273.542 |
| (0,0,255) | 29.070 | (197,197,255) | 203.612 | 232.682 |
| (128,128,128) | 128.000 | (127,127,127) | 127.000 | 255.000 |

Thus the grayscale negative is exact, but the RGB negative is **not** an exact
luminance complement for saturated colours. This is a design limitation of
“apply only to Y” (README Rule 4), not an implementation arithmetic bug.

### 3.4 Otsu threshold selection

The implementation computes

$$
\sigma_B^2(t)=\frac{(\mu_T\omega_0-\mu)^2}{\omega_0\omega_1}
$$

with `np.divide(..., where=denom>0)`. The independent brute-force test computes
the equivalent `ω0·ω1·(μ0−μ1)²` in a loop. Results matched on:

* a bimodal image (10/200);
* a full 0..255 ramp;
* a uniform 42 image;
* 20 fixed-seed random images.

For ties, both use the first maximum (`np.argmax` and strict `>` in the loop).
For a single-class image all variances are zero; the selected threshold is 0 and
the result is undefined mathematically (BUG-08).

### 3.5 Adaptive threshold

The production code uses an integral image; the reference uses explicit loops.
Both use edge-replicated padding and strict `>`. Results matched exactly for:

* random `13×10` images, block sizes 3, 5, 7, 11, `c=2.5`;
* random `11×9` images, block sizes 3/5/7, `c=0,2,-3`;
* a `4×5` image with block size 9 (larger than the image).

This verifies the inclusion-exclusion formula and the padding offsets.

---

## 4. Worked verification examples

Full step-by-step examples with actual output are in
[`examples.md`](examples.md). Key checks:

* Negative: `[0,64,128,192,255] → [255,191,127,63,0]`.
* Log: `10 → 110`, `100 → 212`, `255 → 255`.
* Gamma 0.5: `10 → 50`, `100 → 159`; gamma 2: `10 → 0`, `100 → 88`.
* Contrast stretch (50,200,30,220): `125 → 125`, `201 → 220` (ideal 220.636,
  truncated).
* Bit plane 181: bits 0..7 = `1,0,1,0,1,1,0,1`; planes 7 and 5 reconstruct 160.
* Global threshold T=127: `[0,127,128,255] → [0,0,255,255]`.
* Otsu bimodal 10/200: `T*=10`; output `[0,0,255,255;0,255,255,0]`.
* Adaptive 3×3, constant 100: c=0 → all 0; c=1 → all 255.
* Adaptive 3×3 with centre 200: only centre becomes 255.

---

## 5. Assumptions and constraints

1. Inputs are `uint8` arrays of shape `(H,W)` or `(H,W,3)`; other dtypes/shapes
   are rejected by the implemented algorithms.
2. RGB channel order at the algorithm boundary is RGB; file I/O converts to/from
   BGR.
3. `gamma` is finite and positive; contrast control points satisfy
   `0≤r1<r2≤255`, `0≤s1≤s2≤255`; slice bounds satisfy
   `0≤A≤B≤255`; bit planes are integers 0..7; thresholds are integers 0..255;
   adaptive block size is odd and ≥3; `c` is finite.
4. Otsu assumes at least two intensity classes for a meaningful threshold.
5. Adaptive thresholding assumes edge-replicated borders.
6. Point transforms are applied to luminance for RGB; gamut clipping is
   accepted.
7. Results are quantised to `uint8` by truncation.

---

## 6. Complexity analysis

Let `N = H·W` and let `k` be the number of stored history states.

| Operation | Time | Space |
|---|---|---|
| Negative/log/gamma/contrast | `O(N)` | `O(N)` output |
| Intensity slicing | `O(N)` | `O(N)` output |
| Bit-plane extraction/reconstruction | `O(N)` | `O(N)` output |
| Global threshold | `O(N)` | `O(N)` output |
| Otsu | `O(N + 256)` | `O(256)` |
| Adaptive threshold | `O(N)` | `O(N)` padded + SAT |
| Pipeline apply/undo/redo | `O(N)` copy | `O(kN)` history |
| Image load/save | `O(N)` | `O(N)` |

The implemented modules are vectorised; there are no Python per-pixel loops in
production code. The adaptive threshold's integral image makes its cost
independent of the window size.

---

## 7. Limitations and unverified mathematics

| Area | Status |
|---|---|
| Histogram equalization/matching/CLAHE | NOT IMPLEMENTED (0-byte file); no formulas claimed |
| Box/Gaussian/median/min/max smoothing | NOT IMPLEMENTED; no formulas claimed |
| Laplacian/unsharp/high-boost/Sobel/Prewitt | NOT IMPLEMENTED; no formulas claimed |
| Noise generation/adaptive median/bilateral | NOT IMPLEMENTED; no formulas claimed |
| RGB negative exact complement | Not exact for saturated colours due to gamut clipping |
| 16-bit image handling | Not mathematically verified; loader truncates modulo 256 |
| Otsu uniform image | Undefined; deterministic fallback documented |
| Empty slicing input | Inconsistent validation; manual probe |
| Zoom >100% | GUI defect, not a mathematical property; xfail |

No mathematical claim is made for a function that does not exist. The 1 xfailed
test is a GUI zoom defect, not a failure of the formulas above.

---

## 8. Conclusion

For the implemented grayscale operations, the production code matches the
textbook formulas within the documented one-grey-level quantisation, and the
bit-plane, Otsu and adaptive-threshold implementations match independent
reference algorithms exactly. For RGB intensity transforms, the implementation
is mathematically correct **as a luminance-only transform**; it is not an exact
per-channel negative for saturated colours because of unavoidable RGB gamut
clipping. This distinction is documented rather than hidden.

The mathematical verification does **not** cover Histogram, Smoothing,
Sharpening or Noise, because those modules contain no implementation.
