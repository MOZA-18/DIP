# Mathematical Formulas — Spatial Domain Image Enhancement Studio

> Mathematical reference for the project report and algorithm documentation.

---

## Task 5 — Point Processing II: Slicing & Thresholding (`src/algorithms/slicing.py`)

### 1. Luminance Conversion (ITU-R BT.601)

For an 8-bit grayscale image, the intensity at pixel $(x, y)$ is directly $r(x, y) \in \{0, 1, \dots, 255\}$.
For an RGB image $(R, G, B)$, intensity-based slicing and thresholding operate on a single scalar **luminance** $Y(x, y)$ so every pixel receives one consistent decision without colour-channel speckling:

$$
Y(x, y) = 0.299\,R(x, y) + 0.587\,G(x, y) + 0.114\,B(x, y)
$$

where the coefficients weight green highest ($58.7\%$), red second ($29.9\%$), and blue lowest ($11.4\%$) to match human visual sensitivity.

---

### 2. Intensity (Gray-Level) Slicing

Given an inclusive intensity band $[A, B]$ with $0 \le A \le B \le 255$ and pixel intensity (or luminance) $r(x, y)$:

**Binary mode** (isolates the band on a black background):

$$
s(x, y) =
\begin{cases}
255, & \text{if } A \le r(x, y) \le B \\
0, & \text{otherwise}
\end{cases}
$$

**Background-preserving mode** (highlights the band while keeping original pixels outside):

$$
s(x, y) =
\begin{cases}
255, & \text{if } A \le r(x, y) \le B \\
f(x, y), & \text{otherwise}
\end{cases}
$$

where $f(x, y)$ is the original grayscale value or $(R, G, B)$ triplet.

---

### 3. Bit-Plane Slicing

An 8-bit unsigned integer pixel value $f(x, y) \in [0, 255]$ has binary representation:

$$
f(x, y) = \sum_{k=0}^{7} b_k(x, y)\,2^k, \qquad b_k(x, y) \in \{0, 1\}
$$

#### Bit-Plane Extraction

For a chosen bit plane $k \in \{0, 1, \dots, 7\}$ (where $k = 0$ is the Least Significant Bit, LSB, and $k = 7$ is the Most Significant Bit, MSB), the bit value and its display-scaled binary image are:

$$
b_k(x, y) = \left\lfloor \frac{f(x, y)}{2^k} \right\rfloor \bmod 2 = \big(f(x, y) \gg k\big) \mathbin{\&} 1
$$

$$
s_k(x, y) = 255 \cdot b_k(x, y)
$$

#### Bit-Plane Reconstruction

Reconstructing an image from a selected subset of planes $P \subseteq \{0, 1, \dots, 7\}$ sums only the chosen bits:

$$
\hat{f}(x, y) = \sum_{k \in P} b_k(x, y)\,2^k
$$

Equivalently, using an 8-bit mask $M = \sum_{k \in P} 2^k$ (built with bitwise OR over $1 \ll k$), reconstruction is a single bitwise AND per pixel:

$$
\hat{f}(x, y) = f(x, y) \mathbin{\&} M
$$

When $P = \{0, 1, \dots, 7\}$, $M = 255$ ($11111111_2$), so $\hat{f}(x, y) = f(x, y)$ (exact identity).

---

### 4. Global Thresholding

Given a fixed threshold $T \in \{0, 1, \dots, 255\}$ and pixel intensity (or luminance) $r(x, y)$:

$$
s(x, y) =
\begin{cases}
255, & \text{if } r(x, y) > T \\
0, & \text{otherwise}
\end{cases}
$$

---

### 5. Otsu's Automatic Global Thresholding

Let $n_i$ be the number of pixels with rounded luminance $i \in \{0, 1, \dots, 255\}$, and $N = H \cdot W$ be the total number of pixels. The normalized histogram probability of level $i$ is:

$$
p_i = \frac{n_i}{N}, \qquad \sum_{i=0}^{255} p_i = 1
$$

For a candidate threshold $t \in \{0, 1, \dots, 255\}$, pixels are split into background $C_0 = \{0, \dots, t\}$ and foreground $C_1 = \{t+1, \dots, 255\}$ with cumulative weights and means:

$$
\omega_0(t) = \sum_{i=0}^{t} p_i, \qquad \omega_1(t) = 1 - \omega_0(t)
$$

$$
\mu(t) = \sum_{i=0}^{t} i\,p_i, \qquad \mu_T = \sum_{i=0}^{255} i\,p_i = \mu(255)
$$

Otsu's method selects the threshold $T^*$ that maximizes the **between-class variance** $\sigma_B^2(t)$:

$$
\sigma_B^2(t) = \frac{\big(\mu_T\,\omega_0(t) - \mu(t)\big)^2}{\omega_0(t)\,\omega_1(t)} \quad (\text{for } \omega_0(t)\,\omega_1(t) > 0, \text{ else } 0)
$$

$$
T^* = \arg\max_{0 \le t \le 255} \sigma_B^2(t)
$$

The output image is then produced by applying Global Thresholding with $T = T^*$.

---

### 6. Adaptive (Local Mean) Thresholding

Instead of a single global $T$, adaptive thresholding computes a local threshold $T(x, y)$ from an odd $k \times k$ neighborhood ($k \ge 3$) centered at each pixel $(x, y)$, using edge-replicated border padding and an offset constant $C$:

$$
\bar{r}_{k}(x, y) = \frac{1}{k^2} \sum_{u=-p}^{p} \sum_{v=-p}^{p} r_{\text{pad}}(x + u, y + v), \qquad p = \left\lfloor \frac{k}{2} \right\rfloor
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

#### Fast Computation via 2D Integral Image (Summed-Area Table)

To compute every $k \times k$ window sum in $\mathcal{O}(1)$ per pixel (overall $\mathcal{O}(H \cdot W)$ regardless of $k$), we build a 1-padded cumulative sum table $S$:

$$
S(a, b) = \sum_{i=0}^{a-1} \sum_{j=0}^{b-1} r_{\text{pad}}(i, j)
$$

Then the sum over the $k \times k$ window starting at $(x, y)$ in the padded array is computed in four array lookups:

$$
\sum_{\text{window}(x,y)} r_{\text{pad}} = S(x+k, y+k) - S(x, y+k) - S(x+k, y) + S(x, y)
$$
