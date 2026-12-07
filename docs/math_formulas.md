# Mathematical Formulas — Spatial Domain Image Enhancement Studio

> Mathematical reference, derivations, proofs, worked numerical examples, and automated test verification for the project report and algorithm documentation.

---

## Task 5 — Point Processing II: Slicing & Thresholding (`src/algorithms/slicing.py`)

### Common Domain, Input Contract, and Notation

All functions in `src/algorithms/slicing.py` operate on discrete 8-bit unsigned integer images (`dtype=np.uint8`) over spatial coordinates $(x, y) \in \{0, \dots, H-1\} \times \{0, \dots, W-1\}$:

- **Grayscale input:** 2-D array $f(x, y) \in \{0, 1, \dots, 255\}$ of shape $(H, W)$.
- **RGB colour input:** 3-D array $\mathbf{f}(x, y) = \big(R(x, y), G(x, y), B(x, y)\big) \in \{0, 1, \dots, 255\}^3$ of shape $(H, W, 3)$.
- **Output contract:** Every public operation returns a newly allocated `np.uint8` array $s$ of the exact same shape as the input without mutating the caller's array.
- **Validation assumptions (`_validate_image`):** Non-`ndarray` inputs raise `TypeError`; non-`uint8` dtypes or shapes other than $(H, W)$ and $(H, W, 3)$ raise `ValueError`. Boolean values (`True`, `False`, `np.bool_`) are explicitly rejected wherever integer or real parameters are expected (`_is_int`, `_is_number`).

---

### 1. Luminance Conversion (ITU-R BT.601)

#### Mathematical Definition and Formula

For an 8-bit grayscale image, the scalar intensity at pixel $(x, y)$ is directly $r(x, y) = f(x, y) \in \{0, 1, \dots, 255\}$.
For an RGB image $(R, G, B)$, intensity-based slicing and thresholding (`intensity_slice`, `global_threshold`, `otsu_threshold`, `adaptive_threshold`) compute a single scalar **luminance** $Y(x, y)$ in `_to_luminance` so every pixel receives one consistent spatial decision without per-channel colour speckling:

$$
Y(x, y) = 0.299\,R(x, y) + 0.587\,G(x, y) + 0.114\,B(x, y)
$$

#### Variables and Parameters

- $R(x, y), G(x, y), B(x, y) \in \{0, 1, \dots, 255\}$: Red, Green, and Blue channel intensities at pixel $(x, y)$.
- $w_R = 0.299$, $w_G = 0.587$, $w_B = 0.114$: ITU-R BT.601 luma weights reflecting photopic human visual sensitivity (highest for green at $58.7\%$, medium for red at $29.9\%$, lowest for blue at $11.4\%$).
- $Y(x, y) \in [0, 255]$: Resulting scalar luminance (`np.float32` in `_to_luminance`).

#### Conditions, Range Preservation, and Precision Assumptions

1. **Convex combination / boundedness:** Because $w_R, w_G, w_B > 0$ and $w_R + w_G + w_B = 0.299 + 0.587 + 0.114 = 1.000$, $Y(x, y)$ is a convex combination of $R, G, B$:
   $$
   0 = 1.0 \cdot 0 \le Y(x, y) \le 1.0 \cdot 255 = 255
   $$
2. **Achromatic (neutral) invariance:** In exact real arithmetic, any neutral grey RGB pixel $R = G = B = v$ satisfies $Y = (0.299 + 0.587 + 0.114)\,v = v$. In `_to_luminance`, channels are cast to `np.float32` before multiplication, which introduces an IEEE-754 binary32 rounding offset of order $10^{-6}$ on some neutral levels (e.g., $v = 15$ evaluates to $15.00000095\dots$).

#### Numerical Example and Expected Output

Consider three primary RGB pixels:

| Pixel $(R, G, B)$ | Formula evaluation | Luminance $Y(x, y)$ |
| :--- | :--- | :--- |
| Pure Red $(255, 0, 0)$ | $0.299 \times 255 + 0 + 0$ | $76.245$ |
| Pure Green $(0, 255, 0)$ | $0 + 0.587 \times 255 + 0$ | $149.685$ |
| Pure Blue $(0, 0, 255)$ | $0 + 0 + 0.114 \times 255$ | $29.070$ |

#### Automated Test Verification

- `tests/test_slicing.py::test_luminance_reference_matches_implementation_decisions` verifies RGB cutoff decisions around $T \in \{28, 29, 30, 76, 77, 149, 150\}$ against an independent `float64` BT.601 reference.

---

### 2. Intensity (Gray-Level) Slicing (`intensity_slice`)

#### Mathematical Definition and Formula

Intensity slicing highlights pixels whose scalar intensity or luminance $r(x, y)$ lies inside an **inclusive** target interval $[A, B]$.

**Binary mode (`mode="binary"`, default)** — isolates the target band in white ($255$) on a black ($0$) background:

$$
s(x, y) =
\begin{cases}
255, & \text{if } A \le r(x, y) \le B \\
0, & \text{otherwise}
\end{cases}
$$

**Background-preserving mode (`mode="preserve"`)** — highlights the target band in white ($255$) while preserving original pixel values outside $[A, B]$:

$$
s(x, y) =
\begin{cases}
255, & \text{if } A \le r(x, y) \le B \\
f(x, y), & \text{otherwise}
\end{cases}
$$

For an RGB image $\mathbf{f}(x, y) = (R, G, B)$, $r(x, y) = Y(x, y)$ is evaluated once per pixel: pixels satisfying $A \le Y(x, y) \le B$ map to $(255, 255, 255)$, while pixels outside $[A, B]$ map to $(0, 0, 0)$ in `"binary"` mode or retain their exact $(R(x, y), G(x, y), B(x, y))$ colour in `"preserve"` mode.

#### Variables and Parameters

- `image` ($f$): Input `np.uint8` array of shape $(H, W)$ or $(H, W, 3)$.
- `lower` ($A$): Inclusive lower intensity bound, integer in $\{0, \dots, 255\}$.
- `upper` ($B$): Inclusive upper intensity bound, integer in $\{A, \dots, 255\}$.
- `mode`: String selector in `{"binary", "preserve"}` (default `"binary"`).
- $r(x, y)$: Grayscale intensity $f(x, y)$ for 2-D inputs, or BT.601 luminance $Y(x, y)$ for 3-D RGB inputs.
- $s(x, y)$: Output `np.uint8` pixel (scalar for 2-D, 3-tuple for RGB).

#### Conditions, Assumptions, and Boundary Properties

- **Parameter constraints:** `lower` and `upper` must be integers (excluding `bool`) satisfying $0 \le A \le B \le 255$; violating types raise `TypeError` and out-of-order or out-of-range bounds raise `ValueError`. Invalid `mode` strings raise `ValueError`.
- **Single-level isolation ($A = B = v_0$):** Selects exclusively pixels with $r(x, y) = v_0$ (e.g., $[0, 0]$ isolates pure black; $[255, 255]$ isolates pure white).
- **Full-range saturation ($A = 0, B = 255$):** Since $0 \le r(x, y) \le 255$ holds for every `uint8` pixel, $s(x, y) = 255$ everywhere in both `"binary"` and `"preserve"` modes.

#### Numerical Example and Expected Output

Let the 1-D grayscale strip be $f = [99, 100, 125, 150, 151]$ with band $[A, B] = [100, 150]$:

- Membership mask $(100 \le r \le 150)$: $[\text{False}, \text{True}, \text{True}, \text{True}, \text{False}]$.
- **Expected `"binary"` output:** $s_{\text{binary}} = [0, 255, 255, 255, 0]$.
- **Expected `"preserve"` output:** $s_{\text{preserve}} = [99, 255, 255, 255, 151]$.

For RGB pixels $\big[(255, 0, 0),\, (0, 255, 0)\big]$ with luminances $Y = [76.245,\, 149.685]$ and $[A, B] = [100, 150]$:
- `"binary"` produces $\big[(0, 0, 0),\, (255, 255, 255)\big]$.
- `"preserve"` produces $\big[(255, 0, 0),\, (255, 255, 255)\big]$.

#### Automated Test Verification

- Inclusive bounds & modes: `tests/test_slicing.py::test_intensity_slice_binary_inclusive_bounds`, `tests/test_slicing.py::test_intensity_slice_preserve_keeps_outside_pixels`.
- Boundary bands ($[0,0]$, $[255,255]$, $[0,255]$, $[128,128]$) & exhaustive truth table: `tests/test_slicing.py::test_intensity_slice_boundary_bands`, `tests/test_math_verification.py::test_intensity_slice_truth_table`.
- RGB luminance & colour preservation: `tests/test_slicing.py::test_intensity_slice_rgb_uses_single_luminance_decision`, `tests/test_slicing.py::test_intensity_slice_rgb_preserve_keeps_outside_colour`.
- Invalid bounds & modes: `tests/test_slicing.py::test_intensity_slice_rejects_invalid_arguments`.

---

### 3. Bit-Plane Slicing: Decomposition, Extraction, and Reconstruction

#### 3.1 Rigorous 8-Bit Grayscale Decomposition

Every pixel intensity $f(x, y)$ in an 8-bit unsigned integer image (`dtype=np.uint8`) belongs to the finite integer set $\{0, 1, \dots, 255\} = \{0, 1, \dots, 2^8 - 1\}$. By the base-2 positional numeral theorem (existence and uniqueness of binary expansion), each integer $f(x, y) \in [0, 255]$ admits a **unique** representation as a linear combination of the first eight powers of two:

$$
f(x, y) = \sum_{k=0}^{7} b_k(x, y)\,2^k
$$

#### Meaning of Each Term and Variable

- $f(x, y) \in \{0, 1, \dots, 255\}$: Original 8-bit unsigned integer pixel intensity at spatial coordinates $(x, y)$ (or per-channel intensity $f_c(x, y)$ for RGB channel $c \in \{R, G, B\}$).
- $k \in \{0, 1, 2, 3, 4, 5, 6, 7\}$: Bit-plane index (`plane` parameter), ordered from $k = 0$ (**Least Significant Bit, LSB**, weight $2^0 = 1$, capturing fine detail and sensor noise) to $k = 7$ (**Most Significant Bit, MSB**, weight $2^7 = 128$, capturing coarse global structure and dominant brightness).
- $b_k(x, y) \in \{0, 1\}$: Binary bit value at plane $k$ and pixel $(x, y)$, indicating whether weight $2^k$ is absent ($0$) or present ($1$) in $f(x, y)$. Collecting $b_k(x, y)$ across all $(x, y)$ forms the $k$-th **binary bit plane**.
- $2^k \in \{1, 2, 4, 8, 16, 32, 64, 128\}$: Positional binary weight of plane $k$. Note that the minimum sum (all $b_k = 0$) is $0$, and the maximum sum (all $b_k = 1$) is the geometric series:
  $$
  \sum_{k=0}^{7} 1 \cdot 2^k = \frac{2^8 - 1}{2 - 1} = 256 - 1 = 255
  $$
  which spans $\{0, 1, \dots, 255\}$ bijectively ($2^8 = 256$ distinct 8-bit tuples $(b_7, \dots, b_0) \in \{0, 1\}^8$).

---

#### 3.2 Bit-Plane Extraction (`extract_bit_plane`) and Bitwise Proof

To visualize bit plane $k \in \{0, \dots, 7\}$ as a standard 8-bit binary image, `extract_bit_plane(image, plane)` isolates $b_k(x, y)$ and scales $\{0, 1\} \mapsto \{0, 255\}$:

$$
b_k(x, y) = \left\lfloor \frac{f(x, y)}{2^k} \right\rfloor \bmod 2 = \big(f(x, y) \gg k\big) \mathbin{\&} 1
$$

$$
s_k(x, y) = 255 \cdot b_k(x, y) \in \{0, 255\}
$$

##### Proposition 1 (Equivalence of Bit Extraction and Decomposition Coefficients)

*For any $f(x, y) = \sum_{j=0}^{7} b_j(x, y)\,2^j$ with $b_j(x, y) \in \{0, 1\}$ and any $k \in \{0, \dots, 7\}$, the bitwise expression $\big(f(x, y) \gg k\big) \mathbin{\&} 1$ recovers the exact $k$-th coefficient $b_k(x, y)$.*

**Step-by-step proof:**

1. **Partition the decomposition sum** at index $k$ into lower bits ($j < k$), the target bit ($j = k$), and higher bits ($j > k$):
   $$
   f(x, y) = \sum_{j=0}^{k-1} b_j(x, y)\,2^j + b_k(x, y)\,2^k + \sum_{j=k+1}^{7} b_j(x, y)\,2^j
   $$
2. **Bound the lower-bit remainder:** Since $b_j(x, y) \in \{0, 1\}$, the lower sum $R_k = \sum_{j=0}^{k-1} b_j(x, y)\,2^j$ satisfies:
   $$
   0 \le R_k \le \sum_{j=0}^{k-1} 2^j = 2^k - 1 < 2^k \implies 0 \le \frac{R_k}{2^k} < 1
   $$
3. **Divide by $2^k$ and take the floor (right shift $\gg k$):** For unsigned integers, bitwise right-shifting by $k$ positions equals integer floor division by $2^k$:
   $$
   f(x, y) \gg k = \left\lfloor \frac{f(x, y)}{2^k} \right\rfloor = \left\lfloor \frac{R_k}{2^k} + b_k(x, y) + \sum_{j=k+1}^{7} b_j(x, y)\,2^{j-k} \right\rfloor
   $$
   Because $b_k(x, y) + \sum_{j=k+1}^{7} b_j(x, y)\,2^{j-k}$ is an integer and $0 \le R_k / 2^k < 1$, the fractional part $R_k / 2^k$ drops out:
   $$
   f(x, y) \gg k = b_k(x, y) + 2 \sum_{j=k+1}^{7} b_j(x, y)\,2^{j-k-1}
   $$
4. **Apply modulo 2 (bitwise AND with $1$):** For any non-negative integer $n$, $n \mathbin{\&} 1 = n \bmod 2$ inspects only the $2^0$ bit. Since $2 \sum_{j=k+1}^{7} b_j(x, y)\,2^{j-k-1}$ is an even integer and $b_k(x, y) \in \{0, 1\}$:
   $$
   \big(f(x, y) \gg k\big) \mathbin{\&} 1 = \left(b_k(x, y) + 2 \sum_{j=k+1}^{7} b_j(x, y)\,2^{j-k-1}\right) \bmod 2 = b_k(x, y) \bmod 2 = b_k(x, y). \qquad \blacksquare
   $$

Consequently, dividing the display-scaled plane $s_k(x, y) = 255\,b_k(x, y)$ by $255$ recovers $b_k(x, y) = s_k(x, y) / 255$ without loss.

---

#### 3.3 Bit-Plane Reconstruction (`reconstruct_from_planes`) and Exact Identity Proof

Given an iterable `planes` specifying a subset $P \subseteq \{0, 1, \dots, 7\}$, partial reconstruction retains only the bit planes in $P$:

$$
\hat{f}_P(x, y) = \sum_{k \in P_{\text{unique}}} b_k(x, y)\,2^k = \sum_{k \in P_{\text{unique}}} \frac{s_k(x, y)}{255}\,2^k
$$

where $P_{\text{unique}} = \{k : k \in P\}$ is the deduplicated set of plane indices. In `reconstruct_from_planes`, this sum is evaluated in a single vectorized bitwise operation using an 8-bit integer mask $M$:

$$
M = \big|_{k \in P} (1 \ll k) = \sum_{k \in P_{\text{unique}}} 2^k, \qquad \hat{f}_P(x, y) = f(x, y) \mathbin{\&} M
$$

##### Theorem 2 (Bitmask Equivalence and Exact Full-Plane Reconstruction)

1. *For every subset $P \subseteq \{0, \dots, 7\}$ (including duplicate or unordered elements in `planes`), $(f(x, y) \mathbin{\&} M) = \sum_{k \in P_{\text{unique}}} b_k(x, y)\,2^k$.*
2. *Reconstructing from all eight bit planes $P = \{0, 1, 2, 3, 4, 5, 6, 7\}$ reproduces the original image **exactly**:*
   $$
   \hat{f}_{\{0,\dots,7\}}(x, y) = \sum_{k=0}^{7} b_k(x, y)\,2^k = f(x, y) \qquad \forall\,(x, y).
   $$

**Step-by-step proof:**

1. **Construction and invariance of bitmask $M$:** Each left shift $(1 \ll k) = 2^k$ sets bit $k$ to $1$ and all other bits $j \ne k$ to $0$. Because bitwise OR ($\mid$) is associative, commutative ($a \mid b = b \mid a$), and idempotent ($a \mid a = a$), duplicate or out-of-order indices in `planes` leave $M$ unchanged. At each bit position $k \in \{0, \dots, 7\}$, the $k$-th bit of $M$ is the indicator:
   $$
   m_k = \mathbb{I}(k \in P_{\text{unique}}) =
   \begin{cases}
   1, & \text{if } k \in P_{\text{unique}} \\
   0, & \text{if } k \notin P_{\text{unique}}
   \end{cases}
   \implies M = \sum_{k=0}^{7} m_k\,2^k.
   $$
2. **Bitwise AND over the binary expansion:** Bitwise AND ($\mathbin{\&}$) acts independently on each bit position $k \in \{0, \dots, 7\}$ according to the Boolean product $b_k \mathbin{\&} m_k = b_k \cdot m_k \in \{0, 1\}$. Applying $f(x, y) \mathbin{\&} M$ yields the 8-bit integer whose $k$-th bit is $b_k(x, y) \cdot m_k$:
   $$
   f(x, y) \mathbin{\&} M = \sum_{k=0}^{7} \big(b_k(x, y) \cdot m_k\big)\,2^k = \sum_{k \in P_{\text{unique}}} b_k(x, y)\,2^k = \hat{f}_P(x, y).
   $$
   - *Empty subset ($P = \varnothing$):* $m_k = 0\ \forall k \implies M = 0 \implies \hat{f}_{\varnothing}(x, y) = f(x, y) \mathbin{\&} 0 = 0$.
3. **Exact reconstruction for all eight planes ($P = \{0, 1, 2, 3, 4, 5, 6, 7\}$):**
   - **Via extracted planes and decomposition:** By Proposition 1, extracting every plane $k \in \{0, \dots, 7\}$ recovers the exact binary digits $b_k(x, y) = \big((f(x, y) \gg k) \mathbin{\&} 1\big) = s_k(x, y) / 255$ of $f(x, y) \in \{0, \dots, 255\}$. Summing all eight weighted planes gives:
     $$
     \hat{f}_{\{0,\dots,7\}}(x, y) = \sum_{k=0}^{7} \frac{s_k(x, y)}{255}\,2^k = \sum_{k=0}^{7} b_k(x, y)\,2^k = f(x, y)
     $$
     by the uniqueness of the 8-bit base-2 expansion on `uint8`.
   - **Via bitmask:** When $P_{\text{unique}} = \{0, 1, \dots, 7\}$, every indicator $m_k = 1$, so:
     $$
     M = \sum_{k=0}^{7} 2^k = 2^8 - 1 = 255 = 11111111_2.
     $$
     Since $b_k(x, y) \cdot 1 = b_k(x, y)$ for every $k \in \{0, \dots, 7\}$ and `image` has `dtype=np.uint8` (no bits exist for $k \ge 8$),
     $$
     \hat{f}_{\{0,\dots,7\}}(x, y) = f(x, y) \mathbin{\&} 255 = \sum_{k=0}^{7} b_k(x, y)\,2^k = f(x, y). \qquad \blacksquare
     $$

#### Conditions and Assumptions for Bit-Plane Operations

- **Pixel range and `dtype`:** Input must be `np.uint8` ($f(x, y) \in \{0, \dots, 255\}$). If higher bit depths (e.g., `uint16`) were permitted without validation, summing planes $0..7$ ($M = 255$) would discard bits $k \ge 8$; `_validate_image` enforces `dtype == np.uint8`, guaranteeing completeness of planes $0..7$.
- **Plane parameter validation:** Each plane index must be an integer (not `bool`) in $\{0, \dots, 7\}$ (`TypeError` for non-integers, `ValueError` outside $0..7$). In `reconstruct_from_planes`, `str`, `bytes`, and non-iterables raise `TypeError`.
- **RGB behaviour:** Both `extract_bit_plane` and `reconstruct_from_planes` apply bitwise shifts and masks directly to `image`, operating **independently per channel** $(R, G, B)$. Thus, full 8-plane reconstruction is also an exact per-channel identity on RGB images.

#### Numerical Example Using an 8-Bit Pixel ($f(x, y) = 181$)

Let $f(x, y) = 181 \in \{0, \dots, 255\}$, which has binary representation $181_{10} = 10110101_2$:

| Plane $k$ | Weight $2^k$ | Shifted $f \gg k = \lfloor 181 / 2^k \rfloor$ | Extracted Bit $b_k = (f \gg k) \mathbin{\&} 1$ | Display Output $s_k = 255\,b_k$ | Term $b_k\,2^k$ |
| :---: | :---: | :---: | :---: | :---: | :---: |
| $0$ (LSB) | $1$ | $181$ | $1$ | $255$ | $1$ |
| $1$ | $2$ | $90$ | $0$ | $0$ | $0$ |
| $2$ | $4$ | $45$ | $1$ | $255$ | $4$ |
| $3$ | $8$ | $22$ | $0$ | $0$ | $0$ |
| $4$ | $16$ | $11$ | $1$ | $255$ | $16$ |
| $5$ | $32$ | $5$ | $1$ | $255$ | $32$ |
| $6$ | $64$ | $2$ | $0$ | $0$ | $0$ |
| $7$ (MSB) | $128$ | $1$ | $1$ | $255$ | $128$ |

- **Expected `extract_bit_plane([[181]], k)` outputs ($k = 0 \dots 7$):** `[255, 0, 255, 0, 255, 255, 0, 255]`.
- **Partial reconstruction ($P = \{7, 5\}$):**
  $$
  M = 2^7 + 2^5 = 128 + 32 = 160 = 10100000_2, \qquad \hat{f}_{\{7,5\}} = 181 \mathbin{\&} 160 = 10110101_2 \mathbin{\&} 10100000_2 = 10100000_2 = 160.
  $$
  Reconstruction error is the omitted lower planes: $181 - 160 = b_4 2^4 + b_2 2^2 + b_0 2^0 = 16 + 4 + 1 = 21$.
- **Full 8-plane reconstruction ($P = \{0, 1, 2, 3, 4, 5, 6, 7\}$):**
  $$
  \hat{f}_{\{0,\dots,7\}} = 1 + 0 + 4 + 0 + 16 + 32 + 0 + 128 = 181 = f(x, y).
  $$

#### Automated Test Verification

- Known 8-bit decomposition ($181 = 10110101_2$) and powers of two: `tests/test_slicing.py::test_extract_bit_plane_known_value`, `tests/test_slicing.py::test_extract_bit_plane_powers_of_two_and_endpoints`.
- Exhaustive extraction across all $256$ `uint8` values and all $8$ planes: `tests/test_math_verification.py::test_bit_plane_extraction_exhaustive`.
- Exact 8-plane identity on `0..255` grayscale and RGB: `tests/test_slicing.py::test_reconstruct_all_planes_is_identity`, `tests/test_math_verification.py::test_bit_plane_reconstruction_exhaustive`.
- Equivalence between weighted sum $\sum_{k \in P} (s_k / 255)\,2^k$ and `reconstruct_from_planes`: `tests/test_slicing.py::test_reconstruct_matches_weighted_sum_of_extracted_planes`.
- Partial ($P=\{7,5\}$), empty ($P=\varnothing$), duplicate/unordered indices, per-channel RGB, and invalid plane inputs: `tests/test_slicing.py::test_reconstruct_selected_planes_known_value`, `tests/test_slicing.py::test_reconstruct_empty_plane_set_is_zero`, `tests/test_slicing.py::test_reconstruct_duplicate_and_unordered_planes`, `tests/test_slicing.py::test_extract_bit_plane_rgb_is_per_channel`, `tests/test_slicing.py::test_extract_bit_plane_rejects_invalid_plane`, `tests/test_slicing.py::test_reconstruct_rejects_invalid_planes`.

---

### 4. Global Thresholding (`global_threshold`)

#### Mathematical Definition and Formula

Global thresholding partitions an image into foreground ($255$) and background ($0$) using a single spatially invariant cutoff $T \in \{0, 1, \dots, 255\}$ with a **strict** greater-than comparison:

$$
s(x, y) =
\begin{cases}
255, & \text{if } r(x, y) > T \\
0, & \text{if } r(x, y) \le T
\end{cases}
$$

#### Variables and Parameters

- `image` ($f$): Input `np.uint8` array of shape $(H, W)$ or $(H, W, 3)$.
- `threshold` ($T$): Integer cutoff intensity in $\{0, 1, \dots, 255\}$.
- $r(x, y)$: Grayscale intensity $f(x, y)$ or RGB BT.601 luminance $Y(x, y)$.
- $s(x, y) \in \{0, 255\}$: Binary output pixel (`(0,0,0)` or `(255,255,255)` for RGB).

#### Conditions, Assumptions, and Boundary Behaviour

- **Parameter constraints:** `threshold` must be an integer (not `bool`) in $[0, 255]$ (`TypeError` for non-integers, `ValueError` outside $[0, 255]$).
- **Strict inequality ($r > T$):** Pixels equal to $T$ map to $0$ (background).
  - At minimum threshold $T = 0$: only $r(x, y) = 0$ maps to $0$; all $r(x, y) > 0$ map to $255$.
  - At maximum threshold $T = 255$: since $r(x, y) \le 255$ for every `uint8` pixel, $r(x, y) > 255$ is identically false and the output is **all zeros** ($0$).

#### Numerical Example and Expected Output

For grayscale input $f = [0, 127, 128, 255]$ and $T = 127$:
- Comparisons $r > 127$: $[0 > 127,\, 127 > 127,\, 128 > 127,\, 255 > 127] = [\text{False}, \text{False}, \text{True}, \text{True}]$.
- **Expected output:** $s = [0, 0, 255, 255]$.
- At $T = 0$: $s = [0, 255, 255, 255]$; at $T = 255$: $s = [0, 0, 0, 0]$.

For pure red RGB $(255, 0, 0)$ ($Y = 76.245$): $T = 76 \implies (255, 255, 255)$, while $T = 77 \implies (0, 0, 0)$.

#### Automated Test Verification

- Strict cutoff & boundary values ($T=0, 127, 255$): `tests/test_slicing.py::test_global_threshold_is_strictly_greater`, `tests/test_slicing.py::test_global_threshold_boundaries`, `tests/test_math_verification.py::test_global_threshold_truth_table`.
- RGB BT.601 cutoff & invalid threshold rejection: `tests/test_slicing.py::test_global_threshold_rgb_uses_bt601_luminance`, `tests/test_slicing.py::test_global_threshold_rejects_invalid_threshold`.

---

### 5. Otsu's Automatic Global Thresholding (`otsu_threshold`)

#### Mathematical Definition and Formula

Otsu's method automatically selects an optimal global threshold $T^* \in \{0, 1, \dots, 255\}$ by modelling the intensity histogram as two classes — background $C_0 = \{0, \dots, t\}$ and foreground $C_1 = \{t+1, \dots, 255\}$ — and maximizing the **between-class variance** $\sigma_B^2(t)$.

Let $g(x, y) = \operatorname{rint}\!\big(r(x, y)\big) \in \{0, \dots, 255\}$ denote the round-half-to-even quantized luminance (`np.rint(_to_luminance(image)).astype(np.uint8)`), $n_i$ be the count of pixels with $g(x, y) = i$, and $N = H \cdot W$ be the total pixel count. The normalized histogram probability distribution is:

$$
p_i = \frac{n_i}{N}, \qquad p_i \ge 0, \qquad \sum_{i=0}^{255} p_i = 1
$$

For each candidate threshold $t \in \{0, 1, \dots, 255\}$, define the cumulative class probabilities and cumulative first moments:

$$
\omega_0(t) = \sum_{i=0}^{t} p_i, \qquad \omega_1(t) = \sum_{i=t+1}^{255} p_i = 1 - \omega_0(t)
$$

$$
\mu(t) = \sum_{i=0}^{t} i\,p_i, \qquad \mu_T = \sum_{i=0}^{255} i\,p_i = \mu(255)
$$

When both classes are non-empty ($\omega_0(t)\,\omega_1(t) > 0$), the class conditional means are:

$$
\mu_0(t) = \frac{\mu(t)}{\omega_0(t)}, \qquad \mu_1(t) = \frac{\mu_T - \mu(t)}{\omega_1(t)}
$$

and the between-class variance maximized by `otsu_threshold` is:

$$
\sigma_B^2(t) =
\begin{cases}
\dfrac{\big(\mu_T\,\omega_0(t) - \mu(t)\big)^2}{\omega_0(t)\,\omega_1(t)}, & \text{if } \omega_0(t)\,\omega_1(t) > 0 \\[8pt]
0, & \text{otherwise}
\end{cases}
$$

$$
T^* = \arg\max_{0 \le t \le 255} \sigma_B^2(t)
$$

The final binary output is obtained by invoking `global_threshold(image, T*)`.

#### Step-by-Step Derivation of the Vectorized Formula

Starting from the textbook definition of between-class variance:

1. **Weighted squared deviation of class means from the global mean $\mu_T$:**
   $$
   \sigma_B^2(t) = \omega_0(t)\big(\mu_0(t) - \mu_T\big)^2 + \omega_1(t)\big(\mu_1(t) - \mu_T\big)^2
   $$
2. **Use the law of total expectation** $\mu_T = \omega_0(t)\,\mu_0(t) + \omega_1(t)\,\mu_1(t)$ together with $\omega_0(t) + \omega_1(t) = 1$:
   - $\mu_0(t) - \mu_T = \mu_0(t)(1 - \omega_0(t)) - \omega_1(t)\,\mu_1(t) = \omega_1(t)\big(\mu_0(t) - \mu_1(t)\big)$
   - $\mu_1(t) - \mu_T = \mu_1(t)(1 - \omega_1(t)) - \omega_0(t)\,\mu_0(t) = -\omega_0(t)\big(\mu_0(t) - \mu_1(t)\big)$
   Substituting both into Step 1 yields the two-class separation form:
   $$
   \sigma_B^2(t) = \omega_0\,\omega_1^2(\mu_0 - \mu_1)^2 + \omega_1\,\omega_0^2(\mu_0 - \mu_1)^2 = \omega_0(t)\,\omega_1(t)\,(\omega_1(t) + \omega_0(t))\big(\mu_0(t) - \mu_1(t)\big)^2 = \omega_0(t)\,\omega_1(t)\big(\mu_0(t) - \mu_1(t)\big)^2.
   $$
3. **Eliminate explicit $\mu_0, \mu_1$ divisions via cumulative moments:** Substitute $\mu_0(t) = \mu(t)/\omega_0(t)$ and $\mu_1(t) = (\mu_T - \mu(t))/\omega_1(t)$:
   $$
   \mu_0(t) - \mu_1(t) = \frac{\mu(t)\,\omega_1(t) - (\mu_T - \mu(t))\,\omega_0(t)}{\omega_0(t)\,\omega_1(t)} = \frac{\mu(t)\big(\omega_1(t) + \omega_0(t)\big) - \mu_T\,\omega_0(t)}{\omega_0(t)\,\omega_1(t)} = \frac{\mu(t) - \mu_T\,\omega_0(t)}{\omega_0(t)\,\omega_1(t)}.
   $$
4. **Square and cancel one factor of $\omega_0(t)\,\omega_1(t)$:**
   $$
   \sigma_B^2(t) = \omega_0(t)\,\omega_1(t) \cdot \frac{\big(\mu_T\,\omega_0(t) - \mu(t)\big)^2}{\big(\omega_0(t)\,\omega_1(t)\big)^2} = \frac{\big(\mu_T\,\omega_0(t) - \mu(t)\big)^2}{\omega_0(t)\,\omega_1(t)}. \qquad \blacksquare
   $$
   This allows all $256$ thresholds to be evaluated in $\mathcal{O}(256)$ operations from two cumulative arrays (`w0 = np.cumsum(probs)` and `cum_mean = np.cumsum(np.arange(256) * probs)`).

#### Conditions, Tie-Breaking, and Assumptions

- **Tie-breaking (`np.argmax`):** When a histogram has an empty gap between two modes at levels $a < b$, $\sigma_B^2(t)$ forms a constant maximum plateau across $t \in \{a, a+1, \dots, b-1\}$. `np.argmax` deterministically selects the **first** maximizer $T^* = a$.
- **Uniform single-class images:** If every pixel has the same rounded intensity $v_0$, then $\omega_0(t) = 0$ for $t < v_0$ and $\omega_1(t) = 0$ for $t \ge v_0$, so $\omega_0(t)\,\omega_1(t) = 0$ and $\sigma_B^2(t) = 0$ for all $t$. `np.argmax` returns $T^* = 0$: uniform $0$ maps to all $0$, whereas uniform $v_0 > 0$ maps to all $255$.
- **RGB rounding note:** On RGB inputs, $T^*$ is computed from rounded `np.rint(Y)` bins while final binarization calls `global_threshold(image, T*)` on unrounded $Y(x, y) > T^*$.

#### Numerical Example and Expected Output

Consider the $2 \times 4$ bimodal grayscale image:

$$
f = \begin{bmatrix} 10 & 10 & 200 & 200 \\ 10 & 200 & 200 & 10 \end{bmatrix}, \qquad N = 8
$$

- Histogram probabilities: $p_{10} = 4/8 = 0.5$, $p_{200} = 4/8 = 0.5$, and $p_i = 0$ otherwise.
- Global mean: $\mu_T = 10(0.5) + 200(0.5) = 105$.
- Variance evaluation across $t \in \{0, \dots, 255\}$:
  - For $0 \le t < 10$: $\omega_0(t) = 0 \implies \sigma_B^2(t) = 0$.
  - For $10 \le t < 200$: $\omega_0(t) = 0.5$, $\omega_1(t) = 0.5$, $\mu(t) = 10 \times 0.5 = 5$:
    $$
    \sigma_B^2(t) = \frac{(105 \times 0.5 - 5)^2}{0.5 \times 0.5} = \frac{(52.5 - 5)^2}{0.25} = \frac{47.5^2}{0.25} = \frac{2256.25}{0.25} = 9025.
    $$
  - For $200 \le t \le 255$: $\omega_1(t) = 0 \implies \sigma_B^2(t) = 0$.
- First maximum index: $T^* = \arg\max_t \sigma_B^2(t) = 10$.
- **Expected output (`global_threshold(f, 10)`):**
  $$
  s = \begin{bmatrix} 0 & 0 & 255 & 255 \\ 0 & 255 & 255 & 0 \end{bmatrix}.
  $$

#### Automated Test Verification

- Bimodal & boundary separation: `tests/test_slicing.py::test_otsu_separates_bimodal_image`, `tests/test_slicing.py::test_otsu_boundary_extremes_and_adjacent_levels`, `tests/test_slicing.py::test_otsu_rgb_bimodal_image`.
- Agreement with independent brute-force variance maximization: `tests/test_slicing.py::test_otsu_matches_independent_brute_force_search`, `tests/test_math_verification.py::test_otsu_matches_brute_force`, `tests/test_math_verification.py::test_otsu_matches_brute_force_on_random_images`.
- Uniform single-class deterministic fallback: `tests/test_slicing.py::test_otsu_uniform_image_has_deterministic_output`.

---

### 6. Adaptive (Local Mean) Thresholding (`adaptive_threshold`)

#### Mathematical Definition and Formula

When illumination varies spatially across an image, a single global threshold fails. Adaptive thresholding computes a spatially varying threshold $T(x, y)$ at each pixel $(x, y)$ from the mean intensity of its odd $k \times k$ neighborhood ($k \ge 3$) minus an offset constant $C$:

$$
p = \left\lfloor \frac{k}{2} \right\rfloor = \frac{k - 1}{2}
$$

Let $r_{\text{pad}}$ be the $(H + 2p) \times (W + 2p)$ array obtained by padding $r(x, y)$ with $p$ pixels on each border via **edge replication** (`np.pad(..., pad, mode="edge")`):

$$
r_{\text{pad}}(i, j) = r\big(\operatorname{clip}(i - p,\, 0,\, H - 1),\; \operatorname{clip}(j - p,\, 0,\, W - 1)\big), \qquad 0 \le i < H + 2p,\; 0 \le j < W + 2p.
$$

Then the local $k \times k$ mean centered at original pixel $(x, y)$ (whose top-left corner in $r_{\text{pad}}$ is $(x, y)$) is:

$$
\bar{r}_{k}(x, y) = \frac{1}{k^2} \sum_{u=0}^{k-1} \sum_{v=0}^{k-1} r_{\text{pad}}(x + u, y + v)
$$

$$
T(x, y) = \bar{r}_{k}(x, y) - C
$$

$$
s(x, y) =
\begin{cases}
255, & \text{if } r(x, y) > T(x, y) \\
0, & \text{otherwise}
\end{cases}
$$

#### Variables and Parameters

- `image` ($f$): Input `np.uint8` array of shape $(H, W)$ or $(H, W, 3)$.
- `block_size` ($k$, default `11`): Odd neighborhood side length ($k \in \{3, 5, 7, \dots\}$); window contains $k^2$ pixels with radius $p = (k-1)/2$.
- `c` ($C$, default `2.0`): Finite real scalar (`int` or `float`, excluding `bool`) subtracted from the local mean $\bar{r}_k(x, y)$. Positive $C > 0$ lowers $T(x, y)$ (preventing uniform background regions from triggering noise speckles when paired with a small negative or positive bias as needed); negative $C < 0$ raises $T(x, y)$.
- $S(a, b)$: Zero-bordered `np.float64` 2-D summed-area table (integral image) of shape $(H + 2p + 1, W + 2p + 1)$.

#### Fast Computation and Inclusion–Exclusion Proof (2D Integral Image)

Naively summing each $k \times k$ window requires $\mathcal{O}(k^2)$ operations per pixel ($\mathcal{O}(H W k^2)$ total). `adaptive_threshold` instead constructs a 1-padded `float64` cumulative sum table $S$ (`np.pad(padded, ((1, 0), (1, 0))).cumsum(axis=0).cumsum(axis=1)`):

$$
S(a, b) = \sum_{i=0}^{a-1} \sum_{j=0}^{b-1} r_{\text{pad}}(i, j) \qquad \text{for } 0 \le a \le H + 2p,\; 0 \le b \le W + 2p
$$

with empty sums $S(0, b) = S(a, 0) = 0$.

##### Proposition 2 (2D Summed-Area Table Inclusion–Exclusion Identity)

*For every pixel $(x, y) \in \{0, \dots, H-1\} \times \{0, \dots, W-1\}$, the sum of $r_{\text{pad}}$ over $[x, x+k-1] \times [y, y+k-1]$ equals:*

$$
\sum_{i=x}^{x+k-1} \sum_{j=y}^{y+k-1} r_{\text{pad}}(i, j) = S(x+k, y+k) - S(x, y+k) - S(x+k, y) + S(x, y).
$$

**Step-by-step proof:**

1. Partition the prefix index rectangle $[0, x+k-1] \times [0, y+k-1]$ at row split $x$ and column split $y$ into four pairwise-disjoint sub-rectangles:
   - $R_{00} = [0, x-1] \times [0, y-1]$
   - $R_{01} = [0, x-1] \times [y, y+k-1]$
   - $R_{10} = [x, x+k-1] \times [0, y-1]$
   - $R_{11} = [x, x+k-1] \times [y, y+k-1]$ (the target $k \times k$ window).
2. Let $\Sigma(R)$ denote the sum of $r_{\text{pad}}$ over index set $R$. By finite additivity over disjoint sets:
   - $S(x+k, y+k) = \Sigma(R_{00}) + \Sigma(R_{01}) + \Sigma(R_{10}) + \Sigma(R_{11})$
   - $S(x, y+k) = \Sigma(R_{00}) + \Sigma(R_{01})$
   - $S(x+k, y) = \Sigma(R_{00}) + \Sigma(R_{10})$
   - $S(x, y) = \Sigma(R_{00})$
   (When $x = 0$ or $y = 0$, the corresponding prefix sets are empty and $S(0, \cdot) = S(\cdot, 0) = 0$, so all four equations hold identically at borders too.)
3. Take the alternating linear combination:
   $$
   S(x+k, y+k) - S(x, y+k) - S(x+k, y) + S(x, y)
   = (1 - 1 - 1 + 1)\Sigma(R_{00}) + (1 - 1)\Sigma(R_{01}) + (1 - 1)\Sigma(R_{10}) + \Sigma(R_{11}) = \Sigma(R_{11}). \qquad \blacksquare
   $$

Dividing by $k^2$ yields $\bar{r}_k(x, y)$ in $4$ additions/subtractions and $1$ division ($\mathcal{O}(1)$ per pixel, $\mathcal{O}(H W)$ overall time and space, independent of `block_size`). Accumulation in `np.float64` prevents catastrophic cancellation for large images.

#### Conditions and Assumptions

- `block_size` must be an odd integer $\ge 3$ (`TypeError` if non-int or `bool`, `ValueError` if $< 3$ or even).
- `c` must be a finite real number (`TypeError` if non-numeric, `bool`, or complex; `ValueError` if `NaN` or $\pm\infty$).
- Because the comparison $r(x, y) > \bar{r}_k(x, y) - C$ is **strict**: on a spatially constant image $r(x, y) \equiv v_0$, $\bar{r}_k(x, y) = v_0$ everywhere, so $s(x, y) \equiv 0$ whenever $C \le 0$ and $s(x, y) \equiv 255$ whenever $C > 0$.

#### Numerical Examples and Expected Outputs

1. **Constant $5 \times 5$ image ($r(x, y) = 100$), $k = 3$:**
   - Edge padding preserves $r_{\text{pad}} \equiv 100$, so $\bar{r}_3(x, y) = \frac{9 \times 100}{9} = 100$ at all $25$ pixels.
   - With $C = 0$: $T(x, y) = 100$; $100 > 100$ is False $\implies$ **all $0$**.
   - With $C = 1$: $T(x, y) = 99$; $100 > 99$ is True $\implies$ **all $255$**.

2. **$3 \times 3$ bright-centre impulse ($k = 3$, $C = 0$):**
   $$
   f = \begin{bmatrix} 100 & 100 & 100 \\ 100 & 200 & 100 \\ 100 & 100 & 100 \end{bmatrix}
   $$
   - Every $3 \times 3$ window on the edge-padded $5 \times 5$ array contains eight $100$s and at most one $200$:
     - At centre $(1, 1)$: window contains eight $100$s and one $200$, so $\bar{r}_3(1, 1) = \frac{8(100) + 200}{9} = \frac{1000}{9} \approx 111.111$; since $200 > 111.111$, $s(1, 1) = 255$.
     - At every border/corner pixel $(x, y) \ne (1, 1)$: $r(x, y) = 100$, while $\bar{r}_3(x, y) = \frac{1000}{9} \approx 111.111$ (every $3 \times 3$ window centered in $\{0,1,2\}^2$ includes index $(1,1)$); since $100 > 111.111$ is False, $s(x, y) = 0$.
   - **Expected output:**
     $$
     s = \begin{bmatrix} 0 & 0 & 0 \\ 0 & 255 & 0 \\ 0 & 0 & 0 \end{bmatrix}.
     $$

#### Automated Test Verification

- Constant-image $C = 0$, $C > 0$, $C < 0$ properties: `tests/test_slicing.py::test_adaptive_constant_image_with_zero_offset_is_all_black`, `tests/test_slicing.py::test_adaptive_constant_image_with_positive_and_negative_offsets`.
- $3 \times 3$ bright-centre impulse manual example: `tests/test_slicing.py::test_adaptive_bright_centre_is_detected`.
- Summed-area table exactness against naive loop local-mean reference (including `block_size` larger than image dimensions): `tests/test_slicing.py::test_adaptive_matches_naive_local_mean`, `tests/test_slicing.py::test_adaptive_block_larger_than_image_matches_naive`, `tests/test_math_verification.py::test_adaptive_threshold_matches_naive_integral_image`.
- RGB luminance & invalid `block_size` / `c` rejection: `tests/test_slicing.py::test_adaptive_rgb_uses_luminance`, `tests/test_slicing.py::test_adaptive_rejects_invalid_block_size`, `tests/test_slicing.py::test_adaptive_rejects_invalid_offset`.

---

### 7. Summary Traceability Matrix — Mathematics to Automated QA Tests

| Algorithm / Property | Formula / Theorem | Automated Verification Tests |
| :--- | :--- | :--- |
| **BT.601 Luminance** | $Y = 0.299R + 0.587G + 0.114B$ | `test_slicing.py::test_luminance_reference_matches_implementation_decisions` |
| **Intensity Slicing (`"binary"` & `"preserve"`)** | $s = 255$ on $A \le r \le B$, else $0$ or $f$ | `test_slicing.py::test_intensity_slice_binary_inclusive_bounds`, `test_intensity_slice_preserve_keeps_outside_pixels`, `test_intensity_slice_boundary_bands`, `test_math_verification.py::test_intensity_slice_truth_table` |
| **Bit-Plane Extraction ($k = 0..7$)** | $s_k = 255 \cdot ((f \gg k) \mathbin{\&} 1)$ (Prop. 1) | `test_slicing.py::test_extract_bit_plane_known_value`, `test_extract_bit_plane_powers_of_two_and_endpoints`, `test_math_verification.py::test_bit_plane_extraction_exhaustive` |
| **Bit-Plane Partial & Full Reconstruction** | $\hat{f}_P = \sum_{k \in P} b_k 2^k = f \mathbin{\&} M$; $\hat{f}_{\{0..7\}} = f$ (Thm. 2) | `test_slicing.py::test_reconstruct_all_planes_is_identity`, `test_reconstruct_matches_weighted_sum_of_extracted_planes`, `test_reconstruct_selected_planes_known_value`, `test_math_verification.py::test_bit_plane_reconstruction_exhaustive` |
| **Global Thresholding** | $s = 255 \cdot \mathbb{I}(r > T)$ | `test_slicing.py::test_global_threshold_is_strictly_greater`, `test_global_threshold_boundaries`, `test_math_verification.py::test_global_threshold_truth_table` |
| **Otsu Automatic Thresholding** | $T^* = \arg\max_t \frac{(\mu_T \omega_0 - \mu(t))^2}{\omega_0 \omega_1}$ | `test_slicing.py::test_otsu_separates_bimodal_image`, `test_otsu_matches_independent_brute_force_search`, `test_math_verification.py::test_otsu_matches_brute_force` |
| **Adaptive Thresholding & 2D SAT** | $\bar{r}_k$ via $S(x+k,y+k)-S(x,y+k)-S(x+k,y)+S(x,y)$ (Prop. 2) | `test_slicing.py::test_adaptive_bright_centre_is_detected`, `test_adaptive_matches_naive_local_mean`, `test_math_verification.py::test_adaptive_threshold_matches_naive_integral_image` |
| **Domain & Parameter Validation** | `uint8`, $(H,W)$/$(H,W,3)$, strict type/range bounds | `test_slicing.py::test_rejects_non_numpy_input`, `test_rejects_non_uint8_dtype`, `test_rejects_invalid_shapes` |
