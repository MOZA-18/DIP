# Formula Reference — Implemented DIP Operations

**Scope:** `src/algorithms/intensity.py`, `src/algorithms/slicing.py`,
`src/core/pipeline.py`, `src/core/image_io.py`.

Notation: `r = r(x,y) ∈ {0,…,255}`, output `s`, `L = 256`,
`Q(z) = clip(floor(z), 0, 255)` is the `uint8` quantisation used by the code.
For RGB, `R,G,B` are the public RGB channels.

---

## 1. BT.601 luminance

For an RGB pixel, intensity-based operations use one scalar luminance:

$$
Y(x,y) = 0.299\,R(x,y) + 0.587\,G(x,y) + 0.114\,B(x,y)
$$

**Variables:** `R,G,B ∈ [0,255]`; coefficients sum to `1.0`.
**Assumption:** ITU-R BT.601 luma weights; green is weighted highest to match
human sensitivity.
**Implementation:**
* `intensity.py` uses OpenCV `RGB2YCrCb` / `YCrCb2RGB` and operates on channel 0;
* `slicing.py` computes the weighted sum explicitly in `_to_luminance`.

The two paths are mathematically equivalent up to OpenCV fixed-point rounding
and RGB gamut clipping.

---

## 2. Image negative

### 2.1 Grayscale

$$
s(x,y) = (L-1) - r(x,y) = 255 - r(x,y)
$$

### 2.2 RGB (luminance-only implementation)

$$
Y'(x,y) = 255 - Y(x,y), \qquad C_r' = C_r,\quad C_b' = C_b
$$

then convert `(Y',C_r,C_b)` back to RGB and clip each channel to `[0,255]`.

**Variables:** `Y` is BT.601 luminance; `C_r,C_b` are YCrCb chroma.
**Assumptions:** the transform is applied only to luminance, by design, to
avoid hue distortion (README Rule 4).
**Important limitation:** for saturated colours the RGB reconstruction can fall
outside `[0,255]`; clipping means `Y_out ≠ 255 - Y_in` and the result is not the
per-channel photographic negative. Neutral pixels satisfy the identity within
rounding. See `mathematical-verification.md` §5.1.
**Implementation:** `intensity.negative` → `apply_to_luminance`.

---

## 3. Logarithmic transform

$$
s(x,y) = c \cdot \ln\!\bigl(1 + r(x,y)\bigr),
\qquad c = \frac{255}{\ln(256)} = \frac{255}{\ln(1+255)}
$$

**Variables:** `c` normalises the maximum: at `r=255`,
`s = 255·ln(256)/ln(256) = 255`.
**Properties:** `s(0)=0`, `s(255)=255`, strictly increasing, derivative
`c/(1+r)` decreasing; dark values are expanded more than bright values.
**Implementation:** `c = 255.0 / np.log1p(255)`, `c * np.log1p(values)`;
`np.log1p` is used for numerical accuracy near zero.

---

## 4. Power-law (gamma) correction

$$
s(x,y) = 255 \left(\frac{r(x,y)}{255}\right)^{\gamma}, \qquad \gamma > 0
$$

**Variables:** `γ` is the exponent; `γ < 1` brightens, `γ > 1` darkens,
`γ = 1` is the identity.
**Properties:** endpoints fixed (`s(0)=0`, `s(255)=255`); strictly increasing
for `γ > 0`.
**Assumptions:** `γ` is finite and positive; booleans, strings, zero, negative,
NaN and infinity are rejected.
**Implementation:** `intensity.gamma_correction`; normalises to `[0,1]`, powers,
multiplies by 255, clips/casts.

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

**Degenerate cases handled by the implementation:**
* if `r1 = 0`, the first segment is `s = s1` (avoids division by zero);
* if `r2 = 255`, the third segment is `s = s2` (avoids division by zero).

**Properties:** continuous at `r1` and `r2`; non-decreasing because each slope is
non-negative under the stated assumptions.
**Implementation:** `intensity.contrast_stretching`; segment masks are
`r ≤ r1`, `r1 < r < = r2`, `r > r2`.

---

## 6. Intensity (grey-level) slicing

Given an inclusive band `[A,B]`, `0 ≤ A ≤ B ≤ 255`, and luminance/intensity `r`:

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
**RGB:** one decision per pixel based on `Y`; in binary mode the whole pixel
becomes white/black; in preserve mode outside pixels keep their original RGB.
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
= \bigl(f(x,y)\gg k\bigr)\ \&\ 1
$$

Display-scaled plane:

$$
s_k(x,y)=255\cdot b_k(x,y)\in\{0,255\}.
$$

`k=0` is the least significant bit (LSB), `k=7` the most significant (MSB).

### 7.2 Reconstruction

For a selected subset `P ⊆ {0,…,7}`:

$$
\hat f(x,y)=\sum_{k\in P} b_k(x,y)\,2^k.
$$

With bit mask `M = OR_{k∈P} (1≪k)`:

$$
\hat f(x,y)=f(x,y)\ \&\ M.
$$

**Properties:** `P={0..7}` gives `M=255` and exact identity; `P=∅` gives 0;
duplicate or unordered indices do not change the result.
**RGB:** extraction/reconstruction is per channel.
**Implementation:** `slicing.extract_bit_plane`,
`slicing.reconstruct_from_planes`.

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

For a candidate threshold `t`, define the background `C_0={0..t}` and foreground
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

The selected threshold is

$$
T^*=\arg\max_{0\le t\le255}\sigma_B^2(t),
$$

and the output is `global_threshold(image, T*)`.

**Implementation:** histogram via `np.bincount`, cumulative sums, safe
`np.divide(..., where=denom>0)`, `np.argmax` (first maximum on ties).
**Limitation:** for a single-intensity image, all variances are zero; Otsu is
undefined. The code returns `T*=0`, so a uniform non-zero image becomes all
white. Documented as BUG-08.

---

## 10. Adaptive (local-mean) thresholding

For an odd window size `k ≥ 3`, `p = ⌊k/2⌋`, and edge-replicated padding
`r_pad`:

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

**Fast computation:** build the summed-area table (integral image)

$$
S(a,b)=\sum_{i=0}^{a-1}\sum_{j=0}^{b-1} r_{\text{pad}}(i,j),
$$

then the `k×k` window sum at `(x,y)` is

$$
S(x+k,y+k)-S(x,y+k)-S(x+k,y)+S(x,y),
$$

so every local mean costs `O(1)` and the whole image is `O(HW)` independent of
`k`.

**Assumptions:** `k` odd and ≥3; `C` finite; border mode is edge replication.
**Implementation:** `slicing.adaptive_threshold` with `np.pad(..., mode="edge")`
and `cumsum` twice.

---

## 11. Pipeline state and undo/redo

The pipeline is a state machine over image arrays and history lists:

* `load(I)`: `original ← copy(I)`, `current ← copy(I)`, clear undo/redo/history.
* `apply(f)`: compute `R = f(copy(current))`; validate `R` is an `ndarray` with
  the same shape; if `R.dtype ≠ uint8`, set `R = Q(R)`; push
  `(copy(current), copy(history))` onto the undo stack; clear redo; set
  `current ← R`; append the step name to `history`.
* `undo()`: if possible, push `(copy(current), copy(history))` onto redo, then
  pop the last undo entry into `(current, history)`.
* `redo()`: symmetric.
* `reset()`: push the current state onto undo, clear redo, set
  `current ← copy(original)`, clear history.

**Invariants:** `current` and `original` are independent copies; a failed
`apply` leaves the state unchanged; a new `apply` after undo clears redo.
**Complexity:** each `apply`/`undo`/`redo` copies `O(HW)` data; history memory is
`O(kHW)` for `k` stored states.

---

## 12. Image I/O conventions

* Public algorithm boundary: RGB.
* OpenCV file boundary: BGR.
* `save_image`: `RGB → BGR` for 3-channel arrays, then `cv2.imwrite`.
* `load_image`: `BGR → RGB` for 3 channels, `BGRA → RGB` for 4 channels (alpha
  dropped), grayscale kept 2-D.
* `to_ctk_image`: scale
  `min(max_w/w, max_h/h, 1.0)`, integer size `(max(1,⌊w·scale⌋), max(1,⌊h·scale⌋))`;
  never upscales.
* **Known limitation:** 16-bit input is cast with `astype(np.uint8)` (modulo
  256) instead of being scaled or rejected (BUG-05).

---

## 13. Complexity summary

| Operation | Time | Extra space |
|---|---|---|
| Negative / log / gamma / contrast stretch | `O(HW)` | `O(HW)` output |
| Intensity slicing | `O(HW)` | `O(HW)` output |
| Bit-plane extraction/reconstruction | `O(HW)` | `O(HW)` output |
| Global threshold | `O(HW)` | `O(HW)` output |
| Otsu | `O(HW + 256)` | `O(256)` histogram/cumulative arrays |
| Adaptive threshold | `O(HW)` (integral image) | `O(HW)` padded/SAT arrays |
| Pipeline apply/undo/redo | `O(HW)` copy | `O(kHW)` history |
| Image load/save | `O(HW)` | `O(HW)` |

All production algorithms are vectorised; no Python per-pixel loops are used in
the implemented modules.
