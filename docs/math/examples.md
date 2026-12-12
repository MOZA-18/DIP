# Worked Examples — Actual Program Output

**Date:** 2026-12-12
**Source:** real calls to the modules in `src/algorithms/` and `src/core/`.
Outputs below were captured from execution (and independently recomputed in
`verification-run.txt`); they are not hand-written expected values.

Quantisation note:

* intensity and sharpening cast with `np.clip(z,0,255).astype(np.uint8)`, which
  **truncates** (BUG-09/BUG-14);
* smoothing and histogram use `np.clip(np.rint(z),0,255).astype(np.uint8)`,
  which **rounds**.

---

## Example 1 — Grayscale negative

Formula: `s = 255 - r`.

Input and actual output:

| `r` | 0 | 64 | 128 | 192 | 255 |
|---|---:|---:|---:|---:|---:|
| `s` | 255 | 191 | 127 | 63 | 0 |

```text
negative([[0, 64, 128, 192, 255]]) = [[255, 191, 127, 63, 0]]
```

`negative(negative(r)) = r` exactly (verified by
`test_negative_is_involution`).

---

## Example 2 — Logarithmic transform

Formula:

$$
s = \frac{255}{\ln(256)}\ln(1+r), \qquad \frac{255}{\ln(256)} \approx 45.9851.
$$

| `r` | `ln(1+r)` | Ideal `s` | Actual `s` |
|---:|---:|---:|---:|
| 0 | 0.000000 | 0.000 | 0 |
| 64 | 4.174387 | 191.96 | 191 |
| 128 | 4.859812 | 223.40 | 223 |
| 192 | 5.262690 | 242.02 | 242 |
| 255 | 5.545177 | 255.00 | 255 |

```text
log_transform([[0, 64, 128, 192, 255]]) = [[0, 191, 223, 242, 255]]
```

The maximum absolute difference from the ideal formula is below one grey level
(truncation).

---

## Example 3 — Gamma correction

Formula: `s = 255 (r/255)^γ`.

### γ = 0.5 (brighten)

| `r` | 0 | 64 | 128 | 192 | 255 |
|---|---:|---:|---:|---:|---:|
| Ideal `s` | 0.00 | 127.75 | 180.37 | 221.01 | 255.00 |
| Actual `s` | 0 | 127 | 180 | 221 | 255 |

### γ = 2.0 (darken)

| `r` | 0 | 64 | 128 | 192 | 255 |
|---|---:|---:|---:|---:|---:|
| Ideal `s` | 0.00 | 16.06 | 64.25 | 144.56 | 255.00 |
| Actual `s` | 0 | 16 | 64 | 144 | 255 |

```text
gamma_correction(probe, 0.5) = [[0, 127, 180, 221, 255]]
gamma_correction(probe, 2.0) = [[0, 16, 64, 144, 255]]
```

At `γ = 1`, the output is exactly the input for all 0..255
(`test_gamma_one_is_identity`).

---

## Example 4 — Piecewise-linear contrast stretching

Parameters: `r1=50`, `r2=200`, `s1=30`, `s2=220`.

Input: `[0, 25, 50, 51, 125, 200, 201, 255]`.

Segment calculations:

* `r=0`: `(30/50)·0 = 0`
* `r=25`: `(30/50)·25 = 15`
* `r=50`: `(30/50)·50 = 30`
* `r=51`: `30 + (190/150)·1 = 31.267 → 31`
* `r=125`: `30 + (190/150)·75 = 125`
* `r=200`: `30 + (190/150)·150 = 220`
* `r=201`: `220 + (35/55)·1 = 220.636 → 220`
* `r=255`: `220 + (35/55)·55 = 255`

```text
contrast_stretching(input, 50, 200, 30, 220)
= [0, 15, 30, 31, 125, 220, 220, 255]
```

The mapping is continuous at `r=50` (30) and `r=200` (220) and non-decreasing.

---

## Example 5 — RGB negative and the gamut limitation

Input: `[(255,0,0), (0,255,0), (0,0,255), (128,128,128)]`.

BT.601 luminance `Y = 0.299R + 0.587G + 0.114B`:

```text
Y_in = [76.245, 149.685, 29.070, 128.000]
```

Actual output:

```text
negative(RGB) = [(255,103,103), (0,211,0), (197,197,255), (127,127,127)]
Y_out         = [148.448, 123.857, 203.612, 127.000]
Y_in + Y_out  = [224.693, 273.542, 232.682, 255.000]
```

The neutral pixel is inverted within rounding. Saturated primaries are not exact
complements because the inverse YCrCb→RGB conversion is clipped to the RGB gamut
(BUG-06). A true per-channel negative would apply `255 - r` independently.

---

## Example 6 — Intensity slicing

Input: `[99, 100, 125, 150, 151]`, band `[100,150]`, inclusive.

```text
intensity_slice(input, 100, 150, "binary")   = [0, 255, 255, 255, 0]
intensity_slice(input, 100, 150, "preserve") = [99, 255, 255, 255, 151]
```

RGB decision example: pure red has `Y=76.245` and pure green has `Y=149.685`;
with band `[100,150]`, red becomes black and green becomes white in binary mode.
In preserve mode red keeps its original RGB.

---

## Example 7 — Bit-plane slicing

Value `181 = 10110101₂`.

| Plane `k` | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `b_k` | 1 | 0 | 1 | 0 | 1 | 1 | 0 | 1 |
| `255·b_k` | 255 | 0 | 255 | 0 | 255 | 255 | 0 | 255 |

```text
extract_bit_plane([[181]], k) = 255,0,255,0,255,255,0,255  for k = 0..7
reconstruct_from_planes([[181]], [7,5]) = [[160]]   # mask 128+32
reconstruct_from_planes([[181]], range(8)) = [[181]]  # identity
```

With all planes the mask is 255 and reconstruction is exact for every 0..255
(exhaustively tested).

---

## Example 8 — Global threshold

Input `[0, 127, 128, 255]`, `T=127`, strict `>`:

```text
global_threshold(input, 127) = [0, 0, 255, 255]
```

Boundary checks: `T=0` maps only 0 to 0; `T=255` maps every pixel to 0.

---

## Example 9 — Otsu thresholding

Input:

```text
[[10, 10, 200, 200],
 [10, 200, 200, 10]]
```

`p_10 = p_200 = 0.5`, `μ_T = 105`. For any `t` with `10 ≤ t < 200`:
`ω0=ω1=0.5`, `μ = 0.5·10 = 5`, so

```text
σ_B² = (105·0.5 − 5)² / (0.5·0.5)
     = (52.5 − 5)² / 0.25
     = 47.5² / 0.25
     = 2256.25 / 0.25
     = 9025
```

The maximum is a plateau; `np.argmax` selects the first index, `T*=10` (the
independent brute-force loop agrees). Applying the threshold:

```text
otsu_threshold(input) = [[0, 0, 255, 255],
                         [0, 255, 255, 0]]
```

Uniform-image caveat: every variance is zero, the code returns `T*=0`, and a
uniform 128 image becomes all white (BUG-08).

---

## Example 10 — Adaptive local-mean threshold

### Constant image

Input `5×5` of value 100, block size 3. Every local mean is 100.

* `c=0`: threshold 100; `100 > 100` false → all 0.
* `c=1`: threshold 99; `100 > 99` true → all 255.

```text
adaptive_threshold(100-image, 3, 0) = all 0
adaptive_threshold(100-image, 3, 1) = all 255
```

### Bright centre

Input `3×3` with 100 everywhere and centre 200, block size 3, `c=0`. Every
window includes the centre, so its mean is `(8·100+200)/9 = 111.111`.

* centre: `200 > 111.111` → 255
* other pixels: `100 > 111.111` false → 0

```text
[[  0,   0,   0],
 [  0, 255,   0],
 [  0,   0,   0]]
```

The integral-image implementation matched a naive loop reference for block
sizes 3, 5, 7 and 11 on random images.

---

## Example 11 — Histogram counts and CDF

Input `[0, 0, 1, 2]`:

```text
counts (bins 0..3) = [2, 1, 1, 0]
CDF    (bins 0..3) = [0.5, 0.75, 1.0, 1.0]
CDF[-1]            = 1.000000
```

The occupied bins are 0, 1 and 2; bin 3 is empty but its CDF value remains 1.

---

## Example 12 — Histogram equalization

Same input `[0, 0, 1, 2]`. `cdf_min = CDF[0] = 0.5` count-wise (first occupied
bin), `N=4`, denominator `4 - 2 = 2`.

```text
LUT[0] = round((2-2)·255/2) = 0
LUT[1] = round((3-2)·255/2) = 128
LUT[2] = round((4-2)·255/2) = 255
equalization = [0, 0, 128, 255]
```

The independent loop reference produces the same LUT.

---

## Example 13 — Histogram matching

Source `[0,1,2,3]`, reference `[10,11,12,13]`:

```text
histogram_matching(source, reference) = [[10, 11, 12, 13]]
```

A constant source maps to the reference maximum (`test_histogram_matching_constant_source_maps_to_reference_maximum`).

---

## Example 14 — CLAHE

### One tile

With `tile_grid_size=(1,1)` and a clip limit large enough to disable clipping,
CLAHE equals global equalization exactly:

```text
CLAHE 1 tile high clip == histogram_equalization: True
```

### Constant image (BUG-13)

```text
constant 42, tile grid 8x8, clip_limit 2.0 -> unique = [255]
```

The ideal result would leave the uniform region unchanged. Clip redistribution
spreads the single occupied bin across all 256 bins, producing the extreme
value. Captured by a strict xfail.

---

## Example 15 — Smoothing impulse response

Input: a 3×3 image with a single centre value 90, kernel 3, reflect padding.

```text
box      = [[40, 20, 40],
            [20, 10, 20],
            [40, 20, 40]]
gaussian = [[22, 22, 22],
            [22, 22, 22],
            [22, 22, 22]]
median   = [[0, 0, 0], [0, 0, 0], [0, 0, 0]]
min      = [[0, 0, 0], [0, 0, 0], [0, 0, 0]]
max      = [[90, 90, 90], [90, 90, 90], [90, 90, 90]]
```

The box centre is `90/9 = 10`; the reflected impulse appears in corner windows,
raising corner averages to 40. The Gaussian centre is `4/16·90 = 22.5 → 22`
(round-half-to-even). Median and min remove the isolated impulse; max spreads it.

### Checkerboard input

`[[0,255,0],[255,0,255],[0,255,0]]`, kernel 3:

```text
box centre      = 113   (unique [113, 142])
gaussian centre = 128   (unique [128])
median centre   = 0     (unique [0, 255])
min centre      = 0     (unique [0])
max centre      = 255   (unique [255])
```

---

## Example 16 — Gaussian kernels

Each predefined kernel is a normalised binomial outer product:

```text
Gaussian 3x3 kernel sum = 1.00000000
Gaussian 5x5 kernel sum = 1.00000000
Gaussian 7x7 kernel sum = 1.00000000
```

For example, the 3×3 kernel is

```text
[[1,2,1],
 [2,4,2],
 [1,2,1]] / 16
```

which matches `[1,2,1]ᵀ[1,2,1]/16`.

---

## Example 17 — Laplacian sharpening

Input: 5×5 zero image with centre 10, `alpha=1`.

```text
connectivity 4 centre = 50   # 10 + (4·10)
connectivity 8 centre = 90   # 10 + (8·10)
```

A constant 77 image is unchanged by Laplacian sharpening.

---

## Example 18 — Unsharp masking and high-boost

Unsharp masking with the default 5×5 Gaussian:

```text
unsharp_masking(constant 100) unique = [100]
unsharp_masking(constant 77)  unique = [76]    # BUG-14, one grey level
```

For a constant image the mask is zero, so the ideal result is the input. Float32
truncation can lose one level.

High-boost with `A=1.5` on a constant 100 image:

```text
high_boost_filtering(constant 100, boost=1.5) unique = [50]
```

because `A·I − blur = 1.5·100 − 100 = 50`.

---

## Example 19 — Sobel and Prewitt on a step edge

Input: 7×7 zeros with columns 3..6 equal to 200 (a vertical step).

```text
Sobel   row 3 = [0, 0, 255, 255, 200, 200, 200]
Prewitt row 3 = [0, 0, 255, 255, 200, 200, 200]
```

Both add the gradient magnitude to the original and clip; the strong edge
saturates while the flat regions retain 200.

---

## Example 20 — Noise generation (fixed seed)

### Salt-and-pepper

4×4 constant 128 image, `amount=0.5`, `np.random.seed(0)`:

```text
unique output values = [0, 128, 255]
```

Roughly a quarter of the pixels become white (salt), a quarter black (pepper),
and the rest are unchanged.

### Additive Gaussian

4×4 constant 128 image, `mean=0`, `sigma=10`, `np.random.seed(0)`:

```text
output mean = 134.188
```

The output is `clip(128 + n)` with `n ~ N(0,100)`; the independent reconstruction
of the RNG sequence matches exactly.

### Speckle

4×4 constant 128 image, `sigma=0.1`, `np.random.seed(0)`:

```text
output mean = 136.000
```

The model is `128·(1+n)` clipped; a zero image stays zero.

### Bilateral filter

```text
bilateral constant image unchanged = True
```

---

## Example 21 — Pipeline undo/redo

Input `[0, 64, 128, 192, 255]`.

| Step | `current` | `history` | `can_undo` | `can_redo` |
|---|---|---|---|---|
| load | `[0,64,128,192,255]` | `[]` | False | False |
| apply negative | `[255,191,127,63,0]` | `["negative"]` | True | False |
| undo | `[0,64,128,192,255]` | `[]` | False | True |
| redo | `[255,191,127,63,0]` | `["negative"]` | True | False |

A new `apply` after undo clears redo; `reset` restores the original, clears
history, and is itself undoable.

---

## Example 22 — Image I/O roundtrip and the 16-bit limitation

For an 8-bit RGB PNG:

```text
original = [[[1,2,3],[4,5,6]], [[7,8,9],[250,251,252]]]
loaded   = [[[1,2,3],[4,5,6]], [[7,8,9],[250,251,252]]]
equal    = True
```

Grayscale PNG roundtrip is also exact.

Known limitation: a 16-bit image is cast with `astype(uint8)` (modulo 256):

```text
uint16 input  [0, 256, 65535]
uint8 output  [0,   0,   255]
```

A safe loader should scale or reject 16-bit input (BUG-05). The 8-bit path is
correct.

---

## Example 23 — Complexity illustration

For an `H×W` image:

* negative/log/gamma/contrast/slicing/threshold: one vectorised pass, `O(HW)`;
* Otsu: histogram `O(HW)` + 256-threshold scan, `O(HW + 256)`;
* adaptive threshold: integral image `O(HW)`, each window mean `O(1)`;
* histogram equalization/matching: `O(HW + 256)`;
* CLAHE: `O(HW + tiles·256)`, bilinear per-pixel blending;
* smoothing and sharpening: `O(HW·k²)` windowed operations;
* pipeline apply/undo/redo: `O(HW)` copy; `m` history states use `O(mHW)`.

The raw independent recomputation of every value quoted above is in
[`verification-run.txt`](verification-run.txt).
