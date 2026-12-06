# Worked Examples — Actual Program Output

**Date:** 2026-12-06  
**Source:** real calls to `src/algorithms/intensity.py`,
`src/algorithms/slicing.py`, `src/core/pipeline.py`, and
`src/core/image_io.py`. Outputs below were captured from execution; they are
not hand-written expected values.

Quantisation note: the code casts floats to `uint8` with
`np.clip(z, 0, 255).astype(np.uint8)`, which **truncates**. Some ideal values
therefore differ by one grey level from a rounded result.

---

## Example 1 — Grayscale negative

Formula: `s = 255 - r`.

Input:

```text
r = [0, 64, 128, 192, 255]
```

Calculation:

```text
255 - 0   = 255
255 - 64  = 191
255 - 128 = 127
255 - 192 = 63
255 - 255 = 0
```

Actual output:

```text
s = [255, 191, 127, 63, 0]
```

`negative(negative(r)) = r` exactly (verified by
`test_negative_is_involution`).

---

## Example 2 — Logarithmic transform

Formula:

$$
s = \frac{255}{\ln(256)}\ln(1+r),
\qquad \frac{255}{\ln(256)} \approx 45.9851.
$$

Input and actual output:

| `r` | `ln(1+r)` | Ideal `s` | Actual `s` |
|---:|---:|---:|---:|
| 0 | 0.000000 | 0.000 | 0 |
| 10 | 2.397895 | 110.26 | 110 |
| 50 | 3.931826 | 180.80 | 180 |
| 100 | 4.615121 | 212.22 | 212 |
| 150 | 5.017280 | 230.71 | 230 |
| 200 | 5.303305 | 243.84 | 243 |
| 255 | 5.545177 | 255.00 | 255 |

Program output:

```text
log_transform([0,10,50,100,150,200,255])
= [0, 110, 180, 212, 230, 243, 255]
```

The maximum absolute difference from the ideal formula is below 1 grey level
(truncation).

---

## Example 3 — Gamma correction

Formula: `s = 255 (r/255)^γ`.

Input `[0, 10, 50, 100, 150, 200, 255]`.

### γ = 0.5 (brighten)

| `r` | `(r/255)^0.5` | Ideal `s` | Actual `s` |
|---:|---:|---:|---:|
| 0 | 0.0000 | 0.00 | 0 |
| 10 | 0.1980 | 50.49 | 50 |
| 50 | 0.4428 | 112.92 | 112 |
| 100 | 0.6262 | 159.68 | 159 |
| 150 | 0.7670 | 195.58 | 195 |
| 200 | 0.8856 | 225.83 | 225 |
| 255 | 1.0000 | 255.00 | 255 |

Actual:

```text
gamma_correction(input, 0.5) = [0, 50, 112, 159, 195, 225, 255]
```

### γ = 2.0 (darken)

| `r` | `(r/255)^2` | Ideal `s` | Actual `s` |
|---:|---:|---:|---:|
| 0 | 0.000000 | 0.00 | 0 |
| 10 | 0.001538 | 0.39 | 0 |
| 50 | 0.038447 | 9.80 | 9 |
| 100 | 0.153900 | 39.24 | 39 |
| 150 | 0.346021 | 88.24 | 88 |
| 200 | 0.615225 | 156.88 | 156 |
| 255 | 1.000000 | 255.00 | 255 |

Actual:

```text
gamma_correction(input, 2.0) = [0, 0, 9, 39, 88, 156, 255]
```

At `γ = 1`, the output is exactly the input for all 0..255
(`test_gamma_one_is_identity`).

---

## Example 4 — Piecewise-linear contrast stretching

Parameters: `r1=50`, `r2=200`, `s1=30`, `s2=220`.

Input:

```text
[0, 25, 50, 51, 125, 200, 201, 255]
```

Segment calculations:

* `r=0` (first segment): `(30/50)·0 = 0`
* `r=25`: `(30/50)·25 = 15`
* `r=50`: `(30/50)·50 = 30`
* `r=51` (middle): `30 + (190/150)·1 = 31.267 → 31`
* `r=125`: `30 + (190/150)·75 = 125`
* `r=200`: `30 + (190/150)·150 = 220`
* `r=201` (third): `220 + (35/55)·1 = 220.636 → 220`
* `r=255`: `220 + (35/55)·55 = 255`

Actual output:

```text
contrast_stretching(input, 50, 200, 30, 220)
= [0, 15, 30, 31, 125, 220, 220, 255]
```

The mapping is continuous at `r=50` (30) and `r=200` (220) and non-decreasing
across the whole range.

---

## Example 5 — RGB negative and the gamut limitation

Input row:

```text
RGB = [(255,0,0), (0,255,0), (0,0,255), (128,128,128)]
```

BT.601 luminance `Y = 0.299R + 0.587G + 0.114B`:

```text
Y_in = [76.245, 149.685, 29.070, 128.000]
```

The implementation sets `Y' = 255 - Y`, keeps `Cr`/`Cb`, converts back to RGB
and clips to `[0,255]`.

Actual output:

```text
negative(RGB) = [(255,103,103), (0,211,0), (197,197,255), (127,127,127)]
```

Actual output luminance:

```text
Y_out = [148.448, 123.857, 203.612, 127.000]
Y_in + Y_out = [224.693, 273.542, 232.682, 255.000]
```

Interpretation:

* The neutral pixel `(128,128,128)` is inverted correctly within rounding
  (`128 → 127`, sum 255).
* Saturated primaries are **not** exact complements: the inverse YCrCb→RGB
  conversion produces out-of-gamut channels, which are clipped. For example,
  pure red becomes `(255,103,103)` rather than a cyan complement.
* This is a mathematical limitation of the documented luminance-only design
  (README Rule 4), not an arithmetic error in the formula. A true per-channel
  negative would apply `255 - r` to each channel independently.

---

## Example 6 — Intensity slicing

Input:

```text
[99, 100, 125, 150, 151]
```

Band `[100,150]`, inclusive.

Binary mode:

```text
99  → 0
100 → 255
125 → 255
150 → 255
151 → 0
```

Actual:

```text
intensity_slice(input, 100, 150, "binary")
= [0, 255, 255, 255, 0]
```

Preserve mode keeps values outside the band:

```text
intensity_slice(input, 100, 150, "preserve")
= [99, 255, 255, 255, 151]
```

RGB decision example: pure red `Y=76.245` and pure green `Y=149.685`; with band
`[100,150]`, red becomes black and green becomes white in binary mode. In
preserve mode red keeps its original RGB.

---

## Example 7 — Bit-plane slicing

Value `181 = 10110101₂`.

Bit decomposition:

| Plane `k` | `b_k` | Display value `255·b_k` |
|---:|---:|---:|
| 0 (LSB) | 1 | 255 |
| 1 | 0 | 0 |
| 2 | 1 | 255 |
| 3 | 0 | 0 |
| 4 | 1 | 255 |
| 5 | 1 | 255 |
| 6 | 0 | 0 |
| 7 (MSB) | 1 | 255 |

Actual extraction:

```text
extract_bit_plane([[181]], k)
= 255, 0, 255, 0, 255, 255, 0, 255  for k = 0..7
```

Reconstruction with planes `{7,5}`:

```text
mask = 2^7 + 2^5 = 128 + 32 = 160
181 & 160 = 160
```

Actual:

```text
reconstruct_from_planes([[181]], [7,5]) = [[160]]
```

With all planes `{0..7}`, the mask is 255 and reconstruction is the exact
identity for every value 0..255 (exhaustively tested).

---

## Example 8 — Global threshold

Input:

```text
[0, 127, 128, 255]
```

Threshold `T=127`, strict `>`:

```text
0   > 127? no  → 0
127 > 127? no  → 0
128 > 127? yes → 255
255 > 127? yes → 255
```

Actual:

```text
global_threshold(input, 127) = [0, 0, 255, 255]
```

Boundary checks:

* `T=0`: only 0 maps to 0; all positive values map to 255.
* `T=255`: every pixel maps to 0 because no `uint8` value is `>255`.

---

## Example 9 — Otsu thresholding

Input:

```text
[[10, 10, 200, 200],
 [10, 200, 200, 10]]
```

Histogram: `p_10 = 0.5`, `p_200 = 0.5`; total mean
`μ_T = 0.5·10 + 0.5·200 = 105`.

For any `t` with `10 ≤ t < 200`:

```text
ω0 = 0.5, ω1 = 0.5
μ  = 0.5·10 = 5
σ_B² = (μ_T·ω0 − μ)² / (ω0·ω1)
     = (105·0.5 − 5)² / 0.25
     = (52.5 − 5)² / 0.25
     = 9025
```

The maximum is a plateau; `np.argmax` selects the first index, `T* = 10`.
Applying `global_threshold(..., 10)` gives:

```text
[[  0,   0, 255, 255],
 [  0, 255, 255,   0]]
```

Actual `otsu_threshold(input)` matches this output. For `t < 10`, `ω0=0`; for
`t ≥ 200`, `ω1=0`; both give variance 0 via the safe divide.

Uniform-image caveat: for a single intensity class every variance is zero, so
Otsu is undefined. The implementation returns `T*=0`; a uniform 128 image
becomes all white. This is documented as BUG-08.

---

## Example 10 — Adaptive local-mean threshold

### Constant image

Input `5×5` of value 100, block size 3.

For every pixel the local mean is 100.

* `c=0`: threshold `100`; `100 > 100` is false → all 0.
* `c=1`: threshold `99`; `100 > 99` is true → all 255.

Actual:

```text
adaptive_threshold(100-image, 3, 0) = all 0
adaptive_threshold(100-image, 3, 1) = all 255
```

### Bright centre

Input `3×3` with 100 everywhere and centre 200; block size 3, `c=0`.

The centre window sum is `8·100 + 200 = 1000`, mean `111.111`; the corner/edge
windows also include the centre, so their means are also `111.111`.

* centre: `200 > 111.111` → 255
* other pixels: `100 > 111.111` false → 0

Actual:

```text
[[  0,   0,   0],
 [  0, 255,   0],
 [  0,   0,   0]]
```

The integral-image implementation matched a naive loop reference exactly for
block sizes 3, 5, 7 and 11 on random images.

---

## Example 11 — Pipeline undo/redo

Input `[0, 64, 128, 192, 255]`.

State transitions:

| Step | `current` | `history` | `can_undo` | `can_redo` |
|---|---|---|---|---|
| load | `[0,64,128,192,255]` | `[]` | False | False |
| apply negative | `[255,191,127,63,0]` | `["negative"]` | True | False |
| undo | `[0,64,128,192,255]` | `[]` | False | True |
| redo | `[255,191,127,63,0]` | `["negative"]` | True | False |

Actual output matches the table. A new `apply` after undo clears the redo stack;
`reset` restores the original and clears history while remaining undoable.

---

## Example 12 — Image I/O roundtrip and 16-bit limitation

For an 8-bit RGB PNG, `save_image` converts RGB→BGR for OpenCV and `load_image`
converts BGR→RGB. A test image was saved and reloaded:

```text
original = [[[1,2,3],[4,5,6]], [[7,8,9],[250,251,252]]]
loaded   = [[[1,2,3],[4,5,6]], [[7,8,9],[250,251,252]]]
equal    = True
```

Grayscale PNG roundtrip is also exact.

Known limitation: a 16-bit image is cast with `astype(uint8)`, i.e. modulo 256:

```text
uint16 input  [0, 256, 65535]
uint8 output  [0,   0,   255]
```

A safe loader should scale or reject 16-bit input (BUG-05). The current 8-bit
path is correct.

---

## Example 13 — Complexity illustration

For an `H×W` image:

* negative/log/gamma/contrast/slicing/threshold: one vectorised pass, `O(HW)`;
* Otsu: histogram `O(HW)` + 256-threshold scan, `O(HW + 256)`;
* adaptive threshold: integral image `O(HW)`, each window mean `O(1)`;
* pipeline apply/undo/redo: `O(HW)` copy; `k` history states use `O(kHW)` memory.

No Python per-pixel loop is used in the implemented production algorithms.
