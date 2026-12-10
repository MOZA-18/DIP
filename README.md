# Spatial Domain Image Enhancement Studio

> **Implementation status (QA audit, 2026-12-06):** This README describes the
> intended complete system. On the audited branch only `intensity.py`,
> `slicing.py`, the core pipeline, image I/O and the GUI shell are implemented.
> Histogram, smoothing, sharpening, noise and the GUI control/histogram panels
> are **not implemented** (0-byte files). See
> [`docs/qa/module-status-report.md`](docs/qa/module-status-report.md) for the
> verified status and test evidence.

A desktop Digital Image Processing (DIP) application built with **Python**, **CustomTkinter**, and **NumPy**.

> **Implementation Policy:** Contributors may implement algorithms using pure NumPy matrix operations **or** high-level library functions (such as `cv2`), provided they **fully understand the underlying mathematical theory and internal implementation** and can explain how the algorithm works during code reviews and the final presentation.

---

## 1. Tech Stack & Requirements

- **Language:** Python 3.10+
- **GUI Framework:** `customtkinter` (Modern dark/light UI, `CTkImage` High-DPI canvas scaling, `CTkTabview` for algorithm categories)
- **Core Math & Matrix Engine:** `numpy` (Spatial convolutions, histogram calculations, and pixel transformations)
- **Image I/O & Color Space Conversion:** `opencv-python` (`cv2`) & `Pillow` (`PIL`)
- **Plotting:** `matplotlib` (Embedded real-time Before/After intensity histograms via `FigureCanvasTkAgg`)
- **Testing:** `pytest`

### `requirements.txt`
```text
customtkinter>=5.2.2
numpy>=1.26.0
opencv-python>=4.9.0
Pillow>=10.2.0
matplotlib>=3.8.0
pytest>=8.0.0
```

---

## 2. Quick Start & Installation

```bash
# 1. Clone the repository
git clone [https://github.com/](https://github.com/)<your-org>/dip-spatial-enhancer.git
cd dip-spatial-enhancer

# 2. Create and activate a virtual environment
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the application
python main.py
```

---

## 3. Project Architecture

To prevent merge conflicts across a 10-person team, the codebase separates **GUI code** (`src/gui/`) from **image processing logic** (`src/algorithms/`).

```text
dip-spatial-enhancer/
├── main.py                        # Application entry point
├── requirements.txt               # Project dependencies
├── README.md                      # Project documentation & team split
├── src/
│   ├── core/
│   │   ├── pipeline.py            # Sequential enhancement pipeline & Undo/Redo history stack
│   │   └── image_io.py            # Safe image loading/saving & NumPy <-> CTkImage conversion
│   ├── gui/
│   │   ├── app.py                 # Main CustomTkinter window layout & top toolbar
│   │   ├── image_viewer.py        # Side-by-side Before/After viewer with zoom/fit controls
│   │   ├── control_panel.py       # Tabbed parameter sidebar (sliders, dropdowns, apply buttons)
│   │   └── histogram_panel.py     # Embedded Matplotlib Before/After histogram widget
│   └── algorithms/
│       ├── intensity.py           # Point processing: Negative, Log, Gamma, Contrast Stretch
│       ├── slicing.py             # Intensity/Gray-level slicing, Bit-plane slicing, Thresholding
│       ├── histogram.py           # Histogram calculation, Equalization, and Matching
│       ├── smoothing.py           # Custom 2D convolution, Box, Gaussian, Median, Min/Max filters
│       ├── sharpening.py          # Laplacian, Unsharp Masking, High-Boost, Sobel/Prewitt
│       └── noise.py               # Salt & Pepper, Gaussian, Speckle noise + Bilateral denoising
├── docs/
│   └── math_formulas.md           # Mathematical equations & explanations for the final report
└── tests/
    └── test_algorithms.py         # Automated pytest suite verifying shapes, dtypes, and value ranges
```

---

## 4. Team Segmentation (10 Members)

| Member | Role | Owned Files | Key Responsibilities & Deliverables |
| :--- | :--- | :--- | :--- |
| **1** | **Team Lead & System Architect** | `main.py`<br>`src/core/pipeline.py`<br>`src/core/image_io.py` | Initializes GitHub repo & branches; builds the sequential **Processing Pipeline** (chaining filters); implements **Undo/Redo** history stack and safe `NumPy` $\leftrightarrow$ `PIL` $\leftrightarrow$ `CTkImage` helpers. |
| **2** | **Main Window & Canvas Developer** | `src/gui/app.py`<br>`src/gui/image_viewer.py` | Builds the main `CTk` window, top menu bar (`Open`, `Save`, `Reset`, `Undo/Redo`, `Theme Toggle`), and the side-by-side **Original vs. Processed** image viewer with dynamic resizing. |
| **3** | **Controls & Histogram UI Developer** | `src/gui/control_panel.py`<br>`src/gui/histogram_panel.py` | Builds the `CTkTabview` sidebar (tabs for *Point*, *Histogram*, *Smoothing*, *Sharpening*, *Noise*) with `CTkSlider` parameter controls, and embeds live **Matplotlib Before/After histograms**. |
| **4** | **Point Processing I (Intensity)** | `src/algorithms/intensity.py` | Implements pixel-wise intensity transforms: **Image Negative**, **Log Transformation**, **Power-Law (Gamma) Correction**, and **Piecewise-Linear Contrast Stretching**. |
| **5** | **Point Processing II (Slicing)** | `src/algorithms/slicing.py` | Implements **Gray-Level / Intensity Slicing** (binary & background-preserving modes), **Bit-Plane Slicing** (extracting planes `0–7` and reconstructing from selected planes), and **Global/Adaptive Thresholding**. |
| **6** | **Histogram Processing** | `src/algorithms/histogram.py` | Implements **Histogram & CDF Computation**, **Global Histogram Equalization**, and **Histogram Matching (Specification)** against a reference image. |
| **7** | **Spatial Smoothing Filters** | `src/algorithms/smoothing.py` | Builds 2D border padding (`zero` & `reflect`) and vectorized spatial convolution; implements **Box (Averaging)**, **Weighted Gaussian**, **Median**, **Min**, and **Max** filters ($3\times3$, $5\times5$, $7\times7$). |
| **8** | **Spatial Sharpening & Edges** | `src/algorithms/sharpening.py` | Implements derivative-based enhancement: **Laplacian Sharpening** (4-neighbor & 8-neighbor kernels), **Unsharp Masking**, **High-Boost Filtering**, and **Sobel / Prewitt** gradient magnitude sharpening. |
| **9** | **Noise & Edge-Preserving Denoising** | `src/algorithms/noise.py` | Builds noise generators (**Salt & Pepper**, **Gaussian**, **Speckle**) so the team can degrade images during live demos, plus the **Bilateral** edge-preserving filter. |
| **10** | **QA Testing, Math Docs & Demo** | `tests/test_algorithms.py`<br>`docs/math_formulas.md` | Writes `pytest` unit tests for every algorithm module, catches `uint8` overflow/shape bugs, documents all mathematical formulas for the project report, and prepares demo test images. |

---

## 5. Mandatory Coding Rules & Developer Contract

Every contributor **must** follow these 5 rules so modules integrate seamlessly:

### Rule 1: Strict Separation of Concerns
- **Members 4–9** must **never** import `customtkinter` or `matplotlib` inside `src/algorithms/`.
- **Members 2–3** must **never** write image processing math inside `src/gui/`.

### Rule 2: Standard Function Signature
Every algorithm function in `src/algorithms/` must accept a NumPy `uint8` array as its first argument and return a NumPy `uint8` array of the exact same `(H, W)` or `(H, W, 3)` shape:

```python
import numpy as np

def gamma_correction(image: np.ndarray, gamma: float = 1.0) -> np.ndarray:
    """
    Applies power-law (gamma) transformation: s = c * r^gamma.
    
    Args:
        image: Input image of shape (H, W) or (H, W, 3), dtype uint8.
        gamma: Gamma exponent (> 0). Values < 1 brighten; > 1 darken.
    Returns:
        Processed image with same shape and dtype uint8.
    """
    normalized = image.astype(np.float32) / 255.0
    corrected = np.power(normalized, gamma)
    return np.clip(corrected * 255.0, 0, 255).astype(np.uint8)
```

### Rule 3: Prevent `uint8` Overflow & Underflow
Never perform subtraction, addition, or kernel multiplication directly on `uint8` arrays (`0–255`), or negative values will wrap around to `255`.
- Always convert to `np.float32` before math.
- Always finish with `np.clip(result, 0, 255).astype(np.uint8)`.

### Rule 4: Handling Grayscale vs. Color (RGB) Images
All functions must support both 2D grayscale `(H, W)` and 3D RGB `(H, W, 3)` inputs:
- **Spatial Filters (Smoothing/Sharpening):** Apply channel-by-channel across R, G, and B when `image.ndim == 3`.
- **Histogram Equalization / Intensity Transforms:** Convert RGB to **YCrCb** (or **HSV**), apply the transformation **only to the Luminance (`Y` / `V`) channel**, and convert back to RGB to avoid hue distortion.

### Rule 5: No Slow Nested Pixel Loops
Avoid nested Python `for y in range(H): for x in range(W):` loops—they freeze the GUI on high-resolution photos. Use **NumPy vectorization**, `np.lib.stride_tricks.sliding_window_view`, or an approved high-level library function (provided you can fully explain its internal logic).

---

## 6. Git & GitHub Workflow

1. **Never push directly to `main` or `dev`.**
2. Create a personal feature branch from `dev`:
   ```bash
   git checkout dev
   git pull origin dev
   git checkout -b feat/member4-intensity-transforms
   ```
3. Run `pytest` locally before opening a Pull Request into `dev`.
4. **Member 1 (Team Lead)** and **Member 10 (QA Lead)** review and merge PRs into `dev`, then merge `dev` $\rightarrow$ `main` at each milestone.

---

## 7. Suggested Development Milestones

- **Milestone 1 (Foundation):** Repo setup, `image_io.py`, basic `CustomTkinter` window displaying an image, and algorithm function stubs merged into `dev`.
- **Milestone 2 (Core Algorithms):** Members 4–9 complete and unit-test all spatial enhancement and noise modules.
- **Milestone 3 (Integration):** Member 3 wires sliders and live Matplotlib histograms to all algorithm functions; Member 1 connects the Undo/Redo pipeline.
- **Milestone 4 (QA & Presentation):** Member 10 runs full edge-case testing (grayscale, 4K RGB, extreme slider values) and finalizes `docs/math_formulas.md` for submission.

---

## 8. Team Members

Each team member should fill in their name and role number below:

| Role Number | Role | Member Name |
| :---: | :--- | :--- |
| **1** | Team Lead & System Architect | Moaz Waleed  |
| **2** | Main Window & Canvas Developer | Mohamed Salem |
| **3** | Controls & Histogram UI Developer | Mohanad Galmad |
| **4** | Point Processing I (Intensity) | Omar Mohamed |
| **5** | Point Processing II (Slicing) | |
| **6** | Histogram Processing | |
| **7** | Spatial Smoothing Filters | |
| **8** | Spatial Sharpening & Edges | |
| **9** | Noise & Edge-Preserving Denoising | |
| **10** | QA Testing, Math Docs & Demo | |
