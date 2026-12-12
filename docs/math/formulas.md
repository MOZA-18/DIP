# Formula Reference — Implemented DIP Operations

**Scope:** every implemented function in `src/algorithms/` plus the core
pipeline and image-I/O contracts.

Modules covered:

* `intensity.py` — negative, log, gamma, contrast stretching;
* `slicing.py` — intensity slicing, bit planes, global/Otsu/adaptive threshold;
* `histogram.py` — histogram counts/CDF, equalization, matching, CLAHE;
* `smoothing.py` — padding, windows, box/Gaussian/median/min/max;
* `sharpening.py` — Laplacian, unsharp, high-boost, Sobel, Prewitt;
* `noise.py` — salt-and-pepper, Gaussian, speckle, bilateral filter;
* `pipeline.py` and `image_io.py` — state machine and file conventions.

Notation: `r = r(x,y) ∈ {0,…,255}`, output `s`, `L = 256`. For RGB,
`R,G,B` are the public RGB channels and `Y` is BT.601 luminance. `Q(z)` is the
quantisation used by a module; it is stated explicitly wherever rounding matters.

---

## 1. BT.601 luminance

$$
Y(x,y) = 0.299\,R(x,y) + 0.587\,G(x,y) + 0.114\,B(x,y)
$$

**Assumption:** ITU-R BT.601 luma weights, green weighted highest.

The two production paths differ in quantisation:

* `intensity.py` uses OpenCV `RGB2YCrCb` / `YCrCb2RGB` and transforms channel 0;
* `slicing.py` computes the weighted sum in `float32` and thresholds the float;
* `histogram.py` computes the sum in `float32` and stores
  `rint(Y)` clipped to `[0,255]`;
* `smoothing.py` and `sharpening.py` operate on each channel, not on Y;
* `noise.py` operates on the raw array (all channels for RGB).

---

## 2. Image negative

### 2.1 Grayscale

$$
s(x,y) = 255 - r(x,y)
$$

### 2.2 RGB (luminance-only implementation)

$$
Y' = 255 - Y, \qquad C_r' = C_r,\quad C_b' = C_b,
$$

then convert `(Y',C_r,C_b)` back to RGB and clip each channel to `[0,255]`.

**Limitation:** for saturated colours the inverse conversion can require
out-of-gamut channels, so `Y_out ≠ 255 - Y_in`. Neutral pixels satisfy the
identity within rounding. See BUG-06 and §16.

**Implementation:** `intensity.negative` → `apply_to_luminance`.

---

## 3. Logarithmic transform

$$
s(x,y) = c \cdot \ln\!\bigl(1 + r(x,y)\bigr),
\qquad c = \frac{255}{\ln(256)} \approx 45.9851
$$

**Properties:** `s(0)=0`, `s(255)=255`, strictly increasing; the derivative
`c/(1+r)` decreases, so dark values are expanded more than bright ones.

**Implementation:** `c = 255.0 / np.log1p(255)`, `c * np.log1p(values)`, then
clip and truncate to `uint8`.

---

## 4. Power-law (gamma) correction

$$
s(x,y) = 255 \left(\frac{r(x,y)}{255}\right)^{\gamma}, \qquad \gamma > 0
$$

**Properties:** `γ < 1` brightens, `γ > 1` darkens, `γ = 1` is the identity;
endpoints are fixed.

**Validation:** `γ` must be a finite positive real; booleans, strings, zero,
negative, NaN and infinity are rejected.

**Implementation:** `intensity.gamma_correction`; normalises to `[0,1]`, powers,
multiplies by 255, clips and truncates.

---

## 5. Piecewise-linear contrast stretching

Given control points `(r1,s1)` and `(r2,s2)` with

$$
0 \le r_1 < r_2 \le 255, \qquad 0 \le s_1 \le s_2 \le 255,
$$

the mapping is

$$
s(r)=
\begin{cases}
\dfrac{s_1}{r_1}\,r, & 0 \le r \le r_1,\\[4pt]
s_1 + \dfrac{s_2-s_1}{r_2-r_1}\,(r-r_1), & r_1 < r \le r_2,\\[4pt]
s_2 + \dfrac{255-s_2}{255-r_2}\,(r-r_2), & r_2 < r \le 255.
\end{cases}
$$

**Degenerate cases:** if `r1 = 0` the first segment is `s = s1`; if `r2 = 255`
the third segment is `s = s2` (division-by-zero avoided).

**Properties:** continuous at `r1` and `r2`; non-decreasing because each slope is
non-negative under the stated constraints.

---

## 6. Intensity (grey-level) slicing

For an inclusive band `[A,B]`, `0 ≤ A ≤ B ≤ 255`, and intensity `r`:

**Binary mode:**

$$
s(x,y)=
\begin{cases}
255, & A \le r(x,y) \le B,\\
0, & \text{otherwise}.
\end{cases}
$$

**Background-preserving mode:**

$$
s(x,y)=
\begin{cases}
255, & A \le r(x,y) \le B,\\
f(x,y), & \text{otherwise},
\end{cases}
$$

where `f(x,y)` is the original grayscale value or RGB triplet.

**RGB:** one decision per pixel based on `Y`; binary mode makes the whole pixel
white/black, preserve mode keeps outside RGB pixels unchanged.

**Implementation:** `slicing.intensity_slice`.

---

## 7. Bit-plane slicing

An 8-bit value has the binary expansion

$$
f(x,y)=\sum_{k=0}^{7} b_k(x,y)\,2^k,\qquad b_k\in\{0,1\}.
$$

### 7.1 Extraction

$$
b_k(x,y)=\left\lfloor\frac{f(x,y)}{2^k}\right\rfloor \bmod 2
= \bigl(f(x,y)\gg k\bigr)\ \&\ 1,
$$

displayed as

$$
s_k(x,y)=255\cdot b_k(x,y)\in\{0,255\}.
$$

`k=0` is the least significant bit, `k=7` the most significant bit.

### 7.2 Reconstruction

For a selected subset `P ⊆ {0,…,7}` with mask `M = OR_{k∈P} (1≪k)`:

$$
\hat f(x,y)=\sum_{k\in P} b_k(x,y)\,2^k = f(x,y)\ \&\ M.
$$

**Properties:** `P={0..7}` gives `M=255` and the exact identity; `P=∅` gives 0;
duplicates and unordered indices do not change the result.

**RGB:** extraction and reconstruction are per channel.

**Implementation:** `slicing.extract_bit_plane`, `slicing.reconstruct_from_planes`.

---

## 8. Global thresholding

For a fixed threshold `T ∈ {0,…,255}`:

$$
s(x,y)=
\begin{cases}
255, & r(x,y) > T,\\
0, & r(x,y) \le T.
\end{cases}
$$

The comparison is **strict** (`>`), so `T=255` produces an all-zero image and
`T=0` maps only zero to 0. RGB uses `Y`.

**Implementation:** `slicing.global_threshold`.

---

## 9. Otsu thresholding

Let `n_i` be the number of pixels with (rounded) luminance `i`, `N = HW`, and

$$
p_i=\frac{n_i}{N},\qquad \sum_{i=0}^{255}p_i=1.
$$

For a candidate threshold `t`, background `C_0={0..t}` and foreground
`C_1={t+1..255}`:

$$
\omega_0(t)=\sum_{i=0}^{t}p_i,\qquad
\omega_1(t)=1-\omega_0(t),
$$

$$
\mu(t)=\sum_{i=0}^{t} i\,p_i,\qquad
\mu_T=\sum_{i=0}^{255} i\,p_i.
$$

Otsu's between-class variance is

$$
\sigma_B^2(t)=
\frac{\bigl(\mu_T\,\omega_0(t)-\mu(t)\bigr)^2}
{\omega_0(t)\,\omega_1(t)}
\quad\text{if }\omega_0\omega_1>0,\ \text{else }0.
$$

The selected threshold is `T* = argmax_t σ_B²(t)`, applied as
`global_threshold(image, T*)`.

**Tie-breaking:** `np.argmax` returns the first maximum.

**Limitation:** for a single-intensity image every variance is zero; Otsu is
undefined and the code returns `T*=0` (BUG-08).

**Implementation:** `slicing.otsu_threshold` (histogram + cumulative sums +
`np.divide(..., where=denom>0)`).

---

## 10. Adaptive (local-mean) thresholding

For an odd window size `k ≥ 3`, `p = ⌊k/2⌋`, edge-replicated padding `r_pad`:

$$
\bar r_k(x,y)=\frac{1}{k^2}\sum_{u=-p}^{p}\sum_{v=-p}^{p} r_{\text{pad}}(x+u,y+v),
$$

$$
T(x,y)=\bar r_k(x,y)-C,
$$

$$
s(x,y)=
\begin{cases}
255, & r(x,y) > T(x,y),\\
0, & \text{otherwise}.
\end{cases}
$$

**Fast computation:** build the summed-area table

$$
S(a,b)=\sum_{i=0}^{a-1}\sum_{j=0}^{b-1} r_{\text{pad}}(i,j),
$$

then the `k×k` window sum at `(x,y)` is

$$
S(x+k,y+k)-S(x,y+k)-S(x+k,y)+S(x,y).
$$

Each local mean costs `O(1)`, so the whole image is `O(HW)` independent of `k`.

**Implementation:** `slicing.adaptive_threshold` with `np.pad(..., mode="edge")`
and two `cumsum` passes.

---

## 11. Histogram counts and CDF

For the quantised luminance `g = Y` (grayscale) or `g = rint(Y)` (RGB):

$$
h[i]=\#\{(x,y):g(x,y)=i\},\qquad i=0,\dots,255,
$$

$$
F[i]=\frac{1}{N}\sum_{j=0}^{i}h[j],\qquad F[255]=1.
$$

**Implementation:** `histogram.compute_histogram` returns `(h, F)` as
`int64`/`float32`. It is an analysis utility, not part of the enhancement
pipeline.

---

## 12. Histogram equalization (CDF-min LUT)

Let `i_min` be the first occupied bin and `cdf_min = CDF[i_min-1]` (0 if
`i_min=0`). For every intensity `i`:

$$
L[i]=\operatorname{round}\!\left(
\frac{\mathrm{CDF}[i]-\mathrm{cdf\_min}}{N-\mathrm{cdf\_min}}\cdot 255
\right),
\qquad s(x,y)=L[g(x,y)].
$$

If the denominator is zero (constant image), the identity LUT is used, so a
constant image is unchanged. The LUT is clipped to `[0,255]` and rounded with
`np.rint`.

**Implementation:** `histogram.histogram_equalization` →
`_build_equalization_lut`.

---

## 13. Histogram matching (specification)

Let `F_s` and `F_r` be the normalised CDFs of the source and reference
luminance. The LUT is

$$
L[i]=\min\{j\in\{0,\dots,255\}: F_r[j]\ge F_s[i]\},
$$

implemented as `np.searchsorted(F_r, F_s, side="left")` and clipped to
`[0,255]`. Then `s = L[g_source]`.

**Properties:** a source constant maps to the reference maximum; ramp-to-ramp
matching shifts levels monotonically.

**Implementation:** `histogram.histogram_matching`.

---

## 14. CLAHE (contrast-limited adaptive histogram equalization)

Let the luminance image be divided into `tile_rows × tile_cols` tiles
(bounds computed with `np.linspace(..., dtype=int64)`; the grid is clamped to
the image size).

For each tile with `n_t` pixels:

1. Compute the 256-bin histogram `h`.
2. Clip limit (a multiplier of the average bin count):

$$
\ell=\max\!\left(1,\left\lfloor
\frac{\text{clip\_limit}\cdot n_t}{256}
\right\rfloor\right),
\qquad h_c[i]=\min(h[i],\ell).
$$

3. Redistribute the excess `E = Σ(h[i]-h_c[i])`:

$$
q=\left\lfloor E/256\right\rfloor,\qquad r=E\bmod 256,
$$

$$
h'[i]=h_c[i]+q+\mathbf{1}[i<r].
$$

4. Build a CDF-min equalization LUT `L_t` from `h'` (§12).
5. For each pixel, bilinearly interpolate the LUTs of the four nearest tile
   centres:

$$
s= (1-w_y)\bigl[(1-w_x)L_{00}[g]+w_xL_{01}[g]\bigr]
+ w_y\bigl[(1-w_x)L_{10}[g]+w_xL_{11}[g]\bigr],
$$

with weights clamped to `[0,1]`; the result is rounded and clipped.

**One-tile identity:** with a single tile and a clip limit large enough that no
bin is clipped, CLAHE equals global equalization (verified).

**Limitation (BUG-13):** when a tile contains a single intensity, clipping and
redistribution spread that bin across all 256 bins, so the equalization LUT can
map a constant region to an extreme value instead of leaving it unchanged.

**Implementation:** `histogram.clahe`.

---

## 15. Spatial convolution, padding and windows

For a `k×k` kernel `w` with odd `k`, `p = k//2`, and padding mode
`reflect` or `zero` (constant 0):

$$
s(x,y)=\sum_{u=-p}^{p}\sum_{v=-p}^{p}
I_{\text{pad}}(x+u,y+v)\,w(u+p,v+p).
$$

`sharpening._convolve` flips the kernel before the sum
(`np.flip(kernel, axis=(0,1))`), i.e. it performs true convolution, not
correlation. `smoothing.get_windows` extracts all `k×k` windows from the padded
image with `sliding_window_view`; the reductions below then operate per window.

**Padding (`smoothing.pad_image`):**

* `reflect`: mirror without repeating the edge sample (`np.pad(mode="reflect")`);
* `zero`: constant 0 (`np.pad(mode="constant", constant_values=0)`);
* RGB: only the two spatial axes are padded; the channel axis gets `(0,0)`.

**Result conversion (`smoothing.convert_result`):**

$$
Q_{\text{round}}(z)=\operatorname{clip}(\operatorname{rint}(z),0,255)
\quad\text{cast to }uint8.
$$

Unlike the intensity/sharpening modules, smoothing rounds rather than truncates.

---

## 16. Smoothing filters

All filters accept `kernel_size ∈ {3,5,7}` and `padding ∈ {reflect, zero}`.

### 16.1 Box filter

$$
s(x,y)=\frac{1}{k^2}\sum_{u=-p}^{p}\sum_{v=-p}^{p}
I_{\text{pad}}(x+u,y+v).
$$

### 16.2 Gaussian filter

Predefined normalised binomial kernels:

* `3×3`: `[1,2,1]ᵀ[1,2,1] / 16`;
* `5×5`: `[1,4,6,4,1]ᵀ[1,4,6,4,1] / 256`;
* `7×7`: `[1,6,15,20,15,6,1]ᵀ[1,6,15,20,15,6,1] / 4096`.

$$
s(x,y)=\sum_{u,v}I_{\text{pad}}(x+u,y+v)\,G(u+p,v+p),
\qquad \sum_{u,v}G=1.
$$

Each kernel is the outer product of a binomial row and sums to exactly 1.

### 16.3 Median filter

$$
s(x,y)=\operatorname{median}\{I_{\text{pad}}(x+u,y+v):u,v=-p,\dots,p\}.
$$

### 16.4 Min filter

$$
s(x,y)=\min_{u,v}I_{\text{pad}}(x+u,y+v).
$$

### 16.5 Max filter

$$
s(x,y)=\max_{u,v}I_{\text{pad}}(x+u,y+v).
$$

**Properties:** min ≤ input ≤ max componentwise; median removes isolated
impulses; all filters preserve a constant image; box/Gaussian are linear.

**Implementation:** `smoothing.box_filter`, `gaussian_filter`,
`median_filter`, `min_filter`, `max_filter`.

---

## 17. Sharpening and edge enhancement

### 17.1 Laplacian sharpening

4-connectivity:

$$
\nabla^2 I =
\begin{bmatrix}
0&-1&0\\
-1&4&-1\\
0&-1&0
\end{bmatrix} * I
$$

8-connectivity:

$$
\nabla^2 I =
\begin{bmatrix}
-1&-1&-1\\
-1&8&-1\\
-1&-1&-1
\end{bmatrix} * I
$$

$$
s(x,y)=\operatorname{clip}\bigl(I(x,y)+\alpha\,\nabla^2 I(x,y),0,255\bigr),
\qquad \alpha>0.
$$

**Implementation:** `sharpening.laplacian_sharpening`; truncating `uint8` cast.

### 17.2 Unsharp masking

Let `B = G_{\sigma} * I` be a Gaussian blur with odd `kernel_size` (default 5)
and `sigma > 0`:

$$
M=I-B,\qquad s=\operatorname{clip}\bigl(I+\text{amount}\cdot M,0,255\bigr),
\qquad \text{amount}>0.
$$

**Implementation:** `sharpening.unsharp_masking`; truncating cast.

### 17.3 High-boost filtering

$$
s=\operatorname{clip}\bigl(A\cdot I-B,0,255\bigr),\qquad A\ge 1.
$$

Equivalently `I + (A-1)M`. For a constant image `B=I`, so
`s=(A-1)I`, which is why high-boost darkens a constant image for `1<A<2`.

**Implementation:** `sharpening.high_boost_filtering`.

### 17.4 Sobel and Prewitt gradient sharpening

Sobel kernels:

$$
G_x=
\begin{bmatrix}
-1&0&1\\
-2&0&2\\
-1&0&1
\end{bmatrix},
\qquad
G_y=
\begin{bmatrix}
-1&-2&-1\\
0&0&0\\
1&2&1
\end{bmatrix}.
$$

Prewitt kernels:

$$
G_x=
\begin{bmatrix}
-1&0&1\\
-1&0&1\\
-1&0&1
\end{bmatrix},
\qquad
G_y=
\begin{bmatrix}
-1&-1&-1\\
0&0&0\\
1&1&1
\end{bmatrix}.
$$

For either pair:

$$
g_x=G_x*I,\qquad g_y=G_y*I,\qquad
|\nabla I|=\sqrt{g_x^2+g_y^2},
$$

$$
s=\operatorname{clip}\bigl(I+\text{strength}\cdot|\nabla I|,0,255\bigr),
\qquad \text{strength}>0.
$$

**Implementation:** `sharpening.sobel_sharpening`, `prewitt_sharpening`.

---

## 18. Noise generation and bilateral filtering

### 18.1 Salt-and-pepper noise

Draw one uniform value `u(x,y) ~ U[0,1)` per pixel:

$$
s(x,y)=
\begin{cases}
255\ (\text{salt}), & u < \text{amount}/2,\\
0\ (\text{pepper}), & \text{amount}/2 \le u < \text{amount},\\
I(x,y), & \text{otherwise}.
\end{cases}
$$

For RGB the boolean mask selects whole pixels (all three channels). With
`amount=1`, every pixel becomes salt or pepper in roughly equal proportion; with
`amount=0` the image is unchanged.

**Implementation:** `noise.add_salt_pepper_noise` using the global NumPy RNG.

### 18.2 Additive Gaussian noise

$$
n(x,y)\sim\mathcal N(\mu,\sigma^2),\qquad
s=\operatorname{clip}(I+n,0,255).
$$

Mean and standard deviation of the output are close to the input statistics
when `sigma` is small relative to the clipping range.

**Implementation:** `noise.add_gaussian_noise`.

### 18.3 Speckle (multiplicative) noise

$$
n(x,y)\sim\mathcal N(0,\sigma^2),\qquad
s=\operatorname{clip}\bigl(I + I\cdot n,0,255\bigr)=
\operatorname{clip}\bigl(I(1+n),0,255\bigr).
$$

Because the perturbation is proportional to `I`, bright pixels vary more and a
zero image stays zero.

**Implementation:** `noise.add_speckle_noise`.

### 18.4 Bilateral filter (OpenCV)

For a neighbourhood `Ω` around `(x,y)`:

$$
s(x,y)=
\frac{\sum_{(i,j)\in\Omega}
I(i,j)\,G_{\sigma_s}(\|(i,j)-(x,y)\|)\,
G_{\sigma_r}(|I(i,j)-I(x,y)|)}
{\sum_{(i,j)\in\Omega}
G_{\sigma_s}(\|(i,j)-(x,y)\|)\,
G_{\sigma_r}(|I(i,j)-I(x,y)|)},
$$

where `d` is the neighbourhood diameter, `sigma_color = σ_r` and
`sigma_space = σ_s`. The range weight suppresses averaging across edges, so the
filter reduces noise while preserving strong boundaries.

**Implementation:** `noise.bilateral_filter` delegates to
`cv2.bilateralFilter`. Its exact numerics are implementation-defined, so tests
assert properties (constant-image identity, edge preservation, noise
reduction), not exact arrays.

---

## 19. Pipeline state machine

* `load(I)`: `original ← copy(I)`, `current ← copy(I)`, clear undo/redo/history.
* `apply(f, ...)`: compute `R = f(copy(current), ...)`. Validate that `R` is an
  `ndarray` with the same shape; if `R.dtype ≠ uint8`, set `R = Q(R)` (clip and
  cast). Push `(copy(current), copy(history))` onto undo, clear redo, set
  `current ← R`, append the step name to `history`.
* `undo()`: if possible, push the current state onto redo, then pop the last
  undo entry into `(current, history)`.
* `redo()`: symmetric.
* `reset()`: push the current state onto undo, clear redo, set
  `current ← copy(original)`, clear history.

**Invariants:** `current` and `original` are independent copies; a failed
`apply` leaves the state unchanged; a new `apply` after undo clears redo.

**Complexity:** each operation copies `O(HW)` data; `k` stored states use
`O(kHW)` history memory.

---

## 20. Image I/O conventions

* Public algorithm boundary: **RGB**.
* OpenCV file boundary: **BGR**.
* `save_image`: `RGB → BGR` for 3-channel arrays, then `cv2.imwrite`.
* `load_image`: `BGR → RGB` for 3 channels; `BGRA → RGB` for 4 channels (alpha
  dropped); grayscale kept 2-D.
* `to_ctk_image`: scale `min(max_w/w, max_h/h, 1.0)`, integer size
  `(max(1,⌊w·scale⌋), max(1,⌊h·scale⌋))`; it never upscales (BUG-04).
* **Known limitation:** 16-bit input is cast with `astype(np.uint8)` (modulo
  256) instead of being scaled or rejected (BUG-05).

---

## 21. Complexity summary

Let `N = H·W`, `k` the kernel width, and `m` the number of stored history
states.

| Operation | Time | Extra space |
|---|---|---|
| Negative / log / gamma / contrast stretch | `O(N)` | `O(N)` output |
| Intensity slicing | `O(N)` | `O(N)` output |
| Bit-plane extraction/reconstruction | `O(N)` | `O(N)` output |
| Global threshold | `O(N)` | `O(N)` output |
| Otsu | `O(N + 256)` | `O(256)` |
| Adaptive threshold | `O(N)` (integral image) | `O(N)` padded + SAT |
| Histogram counts/CDF | `O(N + 256)` | `O(256)` |
| Histogram equalization/matching | `O(N + 256)` | `O(N)` output |
| CLAHE | `O(N + tiles·256)` | `O(N + tiles·256)` LUTs |
| Box/Gaussian/median/min/max | `O(N·k²)` (windowed) | `O(N·k²)` windows |
| Laplacian/unsharp/high-boost/Sobel/Prewitt | `O(N·k²)` | `O(N)` output |
| Noise generators | `O(N)` | `O(N)` |
| Bilateral filter | OpenCV implementation-defined | OpenCV implementation-defined |
| Pipeline apply/undo/redo | `O(N)` copy | `O(mN)` history |
| Image load/save | `O(N)` | `O(N)` |

Production algorithms are vectorised except for CLAHE’s per-tile loop and the
natural per-channel loop in sharpening convolution; no per-pixel Python loop is
used in the core algorithms.
