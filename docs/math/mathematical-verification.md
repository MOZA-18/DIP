# Mathematical Verification Report

**Project:** Spatial Domain Image Enhancement Studio
**Scope:** all implemented algorithm and core modules
**Date:** 2026-12-12
**Evidence:** `tests/test_math_verification.py` (32 cases), the per-module test
files, `docs/math/examples.md`, and the raw independent recomputation in
`docs/math/verification-run.txt`

---

## 1. Verification methodology

Correctness is established by comparing the production code with independent
reference calculations, not by re-running the same code.

| Technique | Used for | Where |
|---|---|---|
| Textbook formula in `float64` / `float32` | negative, log, gamma, contrast stretch, thresholds, slicing | `tests/test_intensity.py`, `tests/test_slicing.py` |
| Exhaustive enumeration of all 256 `uint8` values | bit planes, reconstruction, point formulas | `tests/test_math_verification.py` |
| Loop-based CDF-min equalization LUT | histogram equalization | `tests/reference_impl.py` |
| Loop-based CDF matching | histogram matching | `tests/reference_impl.py` |
| One-tile reduction | CLAHE ↔ global equalization | `tests/test_math_verification.py` |
| Explicit loop convolution with reflect/zero padding | box, Gaussian | `tests/reference_impl.py` |
| Explicit window reductions | median, min, max | `tests/reference_impl.py` |
| Binomial outer-product definition | Gaussian kernels | `tests/reference_impl.py` |
| Loop convolution + truncation | Laplacian, unsharp, high-boost, Sobel, Prewitt | `tests/reference_impl.py` |
| Brute-force Otsu over all 256 thresholds | Otsu selection | `tests/reference_impl.py` |
| Naive local-mean loops with edge padding | adaptive threshold | `tests/reference_impl.py` |
| Exact RNG-sequence reconstruction | salt-and-pepper, Gaussian, speckle | `tests/test_noise.py`, `docs/math/verification-run.txt` |
| Properties (identity/edge/noise reduction) | OpenCV bilateral filter | `tests/test_noise.py` |
| Real app / real files | I/O, pipeline, GUI | `tests/test_gui.py`, `tests/test_integration.py`, `tests/test_image_io.py` |

All reference code is in `tests/reference_impl.py` and is **not imported by the
application**.

---

## 2. Verification matrix

| # | Module / property | Verification | Result |
|---|---|---|---|
| 1 | Negative `s=255-r` for all `r` | Exhaustive 0..255 | PASSED |
| 2 | Negative is an involution (grayscale) | Apply twice | PASSED |
| 3 | Log endpoints `0→0`, `255→255` | Explicit values | PASSED |
| 4 | Log formula `c·ln(1+r)` | All 0..255 | PASSED |
| 5 | Log monotone and dark-boosting | Ramp + samples | PASSED |
| 6 | Gamma identity at `γ=1` | All 0..255 | PASSED |
| 7 | Gamma formula for `γ=0.25,0.5,2,3` | All 0..255 | PASSED |
| 8 | Gamma endpoints fixed | `γ=0.25..4` | PASSED |
| 9 | Contrast stretch identity at corners | `r1=0,r2=255,s1=0,s2=255` | PASSED |
| 10 | Contrast piecewise formula | All 0..255 vs reference | PASSED |
| 11 | Continuity at control points | `r=r1`, `r=r2` | PASSED |
| 12 | Monotonicity, degenerate slopes | Ramp; `r1=0`/`r2=255` | PASSED |
| 13 | BT.601 luminance decisions | RGB primaries and threshold boundaries | PASSED |
| 14 | Intensity slicing binary/preserve | Truth table, four bands | PASSED |
| 15 | Bit extraction `b_k` | Exhaustive 256×8 | PASSED |
| 16 | Bit reconstruction `f & M` | Exhaustive 256×subsets | PASSED |
| 17 | Full-plane reconstruction identity | `P={0..7}` | PASSED |
| 18 | Empty-plane reconstruction zero | `P=∅` | PASSED |
| 19 | Global threshold strict `>` | `T=0,1,127,128,254,255` | PASSED |
| 20 | Otsu matches brute force | Bimodal, ramp, uniform | PASSED |
| 21 | Otsu on random images | 20 seeded images | PASSED |
| 22 | Adaptive = naive local mean | Blocks 3/5/7/11, random images | PASSED |
| 23 | Adaptive constant-image behaviour | `c=0` all 0; `c>0` all 255 | PASSED |
| 24 | Histogram counts and CDF | Known image vs `bincount`/`cumsum` | PASSED |
| 25 | Histogram equalization | Loop CDF-min LUT, exhaustive | PASSED |
| 26 | Histogram matching | Loop CDF matching, random images | PASSED |
| 27 | CLAHE one tile | Equals global equalization | PASSED |
| 28 | Box filter | Loop mean, 3/5/7 × padding | PASSED |
| 29 | Gaussian filter and kernels | Loop convolution; binomial sums = 1 | PASSED |
| 30 | Median / min / max filters | Loop order statistics, 3/5/7 | PASSED |
| 31 | Laplacian 4/8 | Impulse response vs loop convolution | PASSED |
| 32 | Unsharp masking | Loop blur + mask reference | PASSED |
| 33 | High-boost filtering | Loop reference `A·I-B` | PASSED |
| 34 | Sobel / Prewitt | Loop gradient reference on a step edge | PASSED |
| 35 | Salt-and-pepper | Exact RNG-sequence reconstruction | PASSED |
| 36 | Gaussian noise | Exact seeded output + statistics | PASSED |
| 37 | Speckle noise | Exact seeded output; zero stays zero | PASSED |
| 38 | Bilateral filter | Constant identity, edge preservation, noise reduction | PASSED |
| 39 | Pipeline undo/redo state consistency | A→B→C→B→A | PASSED |
| 40 | Pipeline shape/dtype contract | All-module chain, RGB | PASSED |
| 41 | I/O RGB↔BGR roundtrip | PNG save/load | PASSED |
| 42 | I/O grayscale roundtrip | PNG save/load | PASSED |

**Automated result:** **824 passed, 2 xfailed (BUG-04, BUG-13), 0 failed,
0 errors, 0 skipped.** Neither xfail is a failure of the formulas: one is a GUI
rendering defect and one is a CLAHE edge case documented as BUG-13.

---

## 3. Numerical accuracy and quantisation

### 3.1 Two quantisation policies

The codebase uses two different casts:

| Policy | Code | Effect |
|---|---|---|
| Truncation | `np.clip(z,0,255).astype(np.uint8)` | `floor(z)` for `z≥0`; used by intensity and sharpening |
| Rounding | `np.clip(np.rint(z),0,255).astype(np.uint8)` | nearest integer; used by smoothing and histogram |

Consequences of truncation in intensity/sharpening:

* maximum absolute error against the real-valued formula is `< 1` grey level;
* `127.5` becomes `127`, not `128` (BUG-09);
* endpoints 0 and 255 are exact for the tested formulas.

Smoothing rounds, so a `22.5` blur value becomes `22` under NumPy’s
round-half-to-even and `23` would require a larger fraction. The independent
loop reference uses the same rounding rule, and all 60 smoothing reference
comparisons matched exactly.

### 3.2 Float precision

* `intensity.py` uses `float32` for normalised values and `float64` for the log
  constant; differences from `float64` references are below one grey level.
* `slicing.py` uses `float32` for BT.601 luminance and `float64` for the Otsu
  histogram and integral image.
* `histogram.py` uses `float32` for luminance and CDF, and `np.rint` for all
  LUTs.
* `smoothing.py` and `sharpening.py` use `float32` windows and kernels; the
  loop references use `float64`. All comparisons matched exactly or within the
  documented one-level tolerance.
* OpenCV’s YCrCb conversion uses fixed-point coefficients and rounding; the
  intensity path can differ from an exact float formula by a small amount. This
  does not affect neutral-pixel tests and is dominated by gamut clipping for
  saturated colours.

### 3.3 RGB gamut clipping

The luminance-only RGB path converts `RGB → YCrCb`, changes `Y`, converts back,
and clips to `[0,255]`. For saturated colours the inverse conversion can require
out-of-gamut channels.

Example (actual program output):

| Input | `Y_in` | Output | `Y_out` | `Y_in+Y_out` |
|---|---:|---|---:|---:|
| (255,0,0) | 76.245 | (255,103,103) | 148.448 | 224.693 |
| (0,255,0) | 149.685 | (0,211,0) | 123.857 | 273.542 |
| (0,0,255) | 29.070 | (197,197,255) | 203.612 | 232.682 |
| (128,128,128) | 128.000 | (127,127,127) | 127.000 | 255.000 |

The grayscale negative is exact; the RGB negative is not an exact luminance
complement for saturated colours. This is a design limitation of “apply only to
Y” (BUG-06), not an arithmetic bug.

### 3.4 Otsu threshold selection

The implementation computes

$$
\sigma_B^2(t)=\frac{(\mu_T\omega_0-\mu)^2}{\omega_0\omega_1}
$$

with `np.divide(..., where=denom>0)`. The independent brute-force test computes
`ω0·ω1·(μ0−μ1)²` in a loop. Results matched on:

* a bimodal image (10/200);
* a full 0..255 ramp;
* a uniform 42 image;
* 20 fixed-seed random images.

For ties, both use the first maximum. For a single-class image all variances are
zero; the selected threshold is 0 and the result is undefined (BUG-08).

### 3.5 Adaptive threshold

Production and reference both use edge-replicated padding and strict `>`.
Results matched exactly for:

* random `13×10` images, block sizes 3, 5, 7, 11, `c=2.5`;
* random `11×9` images, block sizes 3/5/7, `c=0,2,-3`;
* a `4×5` image with block size 9 (larger than the image).

### 3.6 Histogram equalization and matching

* Equalization: the production LUT and the independent loop LUT agreed on all
  256 levels for fixed random images, including the CDF-min case and a constant
  image.
* Matching: the production `searchsorted` LUT and the explicit
  “first reference CDF ≥ source CDF” loop agreed on all 256 levels for fixed
  random source/reference pairs, and on a ramp-to-ramp shift.
* CLAHE with one tile and a clip limit large enough to disable clipping equals
  global equalization exactly.

### 3.7 Smoothing and sharpening

* All five smoothing filters matched loop references for every combination of
  kernel size 3/5/7 and padding reflect/zero on fixed random images.
* Gaussian kernels equal the normalised outer product of the documented binomial
  rows and sum to exactly 1.
* Laplacian, unsharp, high-boost, Sobel and Prewitt matched loop convolution
  references on impulses and step edges within one grey level.

### 3.8 Noise

Noise tests reconstruct the exact RNG call sequence for a fixed seed and compare
the resulting arrays:

* salt-and-pepper: `np.random.rand(H,W)`, split at `amount/2`;
* Gaussian: `np.random.normal(mean, sigma, shape)`, add and clip;
* speckle: `np.random.normal(0, sigma, shape)`, multiply and clip.

All matched exactly. Statistical tests confirm the requested salt fraction and
Gaussian sigma on large images. The bilateral filter is tested by properties
because OpenCV’s numerics are implementation-defined.

---

## 4. Worked verification examples

Full step-by-step examples with actual output are in
[`examples.md`](examples.md). Key checks:

* Negative: `[0,64,128,192,255] → [255,191,127,63,0]`.
* Log: `[0,64,128,192,255] → [0,191,223,242,255]`.
* Gamma 0.5: `[0,64,128,192,255] → [0,127,180,221,255]`.
* Gamma 2.0: `[0,64,128,192,255] → [0,16,64,144,255]`.
* Contrast stretch `(50,200,30,220)`: `[0,25,50,51,125,200,201,255] →
  [0,15,30,31,125,220,220,255]`.
* Bit plane 181: bits 0..7 = `1,0,1,0,1,1,0,1`; planes 7 and 5 reconstruct 160.
* Global threshold T=127: `[0,127,128,255] → [0,0,255,255]`.
* Otsu bimodal 10/200: `T*=10`.
* Histogram equalization `[0,0,1,2] → [0,0,128,255]`.
* Histogram matching `[0,1,2,3] → [10,11,12,13]`.
* Box/Gaussian/median/min/max impulse responses (see `examples.md`).
* Laplacian centre on a 10-impulse: 50 (4-connectivity), 90 (8-connectivity).
* Sobel/Prewitt on a 0|200 step edge: row `[0,0,255,255,200,200,200]`.

---

## 5. Assumptions and constraints

1. Inputs are `uint8` arrays of shape `(H,W)` or `(H,W,3)`; other dtypes/shapes
   are rejected by the implemented algorithms.
2. RGB channel order at the algorithm boundary is RGB; file I/O converts to/from
   BGR.
3. `gamma` is finite and positive; contrast control points satisfy
   `0≤r1<r2≤255`, `0≤s1≤s2≤255`; slice bounds satisfy `0≤A≤B≤255`; bit planes are
   integers 0..7; thresholds are integers 0..255; adaptive block size is odd and
   ≥3; `c` is finite.
4. Otsu assumes at least two intensity classes for a meaningful threshold.
5. Adaptive thresholding assumes edge-replicated borders.
6. Smoothing accepts kernel sizes 3, 5, 7 and padding `reflect`/`zero`.
7. Sharpening accepts positive finite `alpha`, `amount`, `strength`, and boost
   `≥1`; kernels are odd-sized.
8. Noise generators use the global NumPy RNG; determinism is only guaranteed
   under a fixed seed.
9. CLAHE assumes `clip_limit > 0` and positive integer tile grids; the grid is
   clamped to the image size.
10. Results are quantised to `uint8` by truncation (intensity/sharpening) or
    rounding (smoothing/histogram).
11. Bilateral-filter numerics are OpenCV-defined.

---

## 6. Complexity analysis

Let `N = H·W`, `k` the kernel width, and `m` the number of stored history
states.

| Operation | Time | Space |
|---|---|---|
| Negative/log/gamma/contrast | `O(N)` | `O(N)` output |
| Intensity slicing | `O(N)` | `O(N)` output |
| Bit-plane extraction/reconstruction | `O(N)` | `O(N)` output |
| Global threshold | `O(N)` | `O(N)` output |
| Otsu | `O(N + 256)` | `O(256)` |
| Adaptive threshold | `O(N)` | `O(N)` padded + SAT |
| Histogram counts/CDF | `O(N + 256)` | `O(256)` |
| Equalization/matching | `O(N + 256)` | `O(N)` output |
| CLAHE | `O(N + tiles·256)` | `O(N + tiles·256)` |
| Box/Gaussian/median/min/max | `O(N·k²)` | `O(N·k²)` windows |
| Sharpening family | `O(N·k²)` | `O(N)` output |
| Noise generators | `O(N)` | `O(N)` |
| Bilateral | OpenCV-defined | OpenCV-defined |
| Pipeline apply/undo/redo | `O(N)` copy | `O(mN)` history |
| Image load/save | `O(N)` | `O(N)` |

The core algorithms are vectorised; the only repeated Python loops are CLAHE’s
per-tile loop and the per-channel loop in sharpening convolution. No per-pixel
Python loop is used in the point, threshold, histogram or smoothing paths.

---

## 7. Limitations and known defects

| Area | Status |
|---|---|
| RGB negative exact complement | Not exact for saturated colours due to gamut clipping (BUG-06) |
| 16-bit image handling | Loader truncates modulo 256 (BUG-05) |
| Otsu uniform image | Undefined; deterministic fallback documented (BUG-08) |
| CLAHE constant image | Defective; strict xfail (BUG-13) |
| Unsharp constant image | Can lose one grey level (BUG-14) |
| Float `kernel_size` in smoothing | Raw `TypeError` (BUG-15) |
| Zoom >100% | GUI defect, not a mathematical property (BUG-04) |
| Bilateral exact numerics | Not claimed; property tests only |
| 4-channel save | Unhandled public-API path (BUG-11) |

No mathematical claim is made for behaviour that the code does not provide. The
two xfailed tests are defects, not formula failures.

---

## 8. Conclusion

For every implemented family — intensity, slicing, bit planes, global/Otsu/
adaptive thresholding, histogram analysis/equalization/matching/CLAHE, all five
smoothing filters, all five sharpening operators, the three noise generators,
the bilateral filter, the pipeline and 8-bit I/O — the production code matches
an independent textbook or loop-based reference within the documented
quantisation. Integer and bitwise paths match exactly; float paths match within
at most one grey level. The known limitations are reproduced, documented and
kept visible as bugs or strict xfails rather than silently accepted.
