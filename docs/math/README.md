# Mathematical Documentation — DIP Project

**Module 10 deliverable**
**Date:** 2026-12-12
**Scope:** all algorithms that are implemented in the current working tree.

---

## 1. What is documented here

| Document | Contents |
|---|---|
| [`formulas.md`](formulas.md) | Consolidated formulas for every implemented algorithm family, plus pipeline and I/O contracts |
| [`mathematical-verification.md`](mathematical-verification.md) | Independent verification method, 42-property matrix, numerical accuracy, complexity and limitations |
| [`examples.md`](examples.md) | 23 worked examples with actual program output |
| [`verification-run.txt`](verification-run.txt) | Raw output of an independent recomputation of the documented examples |
| [`../math_formulas.md`](../math_formulas.md) | Existing Member 5 slicing reference (preserved) |
| [`../task5_slicing.md`](../task5_slicing.md) | Existing Member 5 developer/integration guide (preserved) |

---

## 2. Implemented mathematical scope

All six algorithm modules and both core modules exist and are verified:

* **Intensity** (`src/algorithms/intensity.py`): image negative, logarithmic
  transform, power-law/gamma correction, piecewise-linear contrast stretching;
  grayscale and RGB via BT.601 luminance.
* **Slicing** (`src/algorithms/slicing.py`): intensity/grey-level slicing,
  bit-plane extraction and reconstruction, global thresholding, Otsu
  thresholding, adaptive local-mean thresholding.
* **Histogram** (`src/algorithms/histogram.py`): histogram counts/CDF,
  histogram equalization (CDF-min LUT), histogram matching (CDF specification),
  CLAHE with clip-limit redistribution and bilinear LUT interpolation.
* **Smoothing** (`src/algorithms/smoothing.py`): padding, window extraction,
  result conversion, box, Gaussian (binomial), median, min and max filters for
  3/5/7 kernels with reflect/zero padding.
* **Sharpening** (`src/algorithms/sharpening.py`): Laplacian (4/8 connectivity),
  unsharp masking, high-boost filtering, Sobel and Prewitt gradient sharpening.
* **Noise** (`src/algorithms/noise.py`): salt-and-pepper, additive Gaussian,
  multiplicative speckle, and OpenCV bilateral filtering.
* **Core** (`src/core/pipeline.py`, `src/core/image_io.py`): state transitions
  for apply/undo/redo/reset, RGB↔BGR file convention, CTkImage scaling.

Nothing in the intended feature set is missing from this document. Known
limitations are documented as defects, not omitted.

---

## 3. Conventions

* Images are 8-bit unsigned integers: `r(x,y) ∈ {0,1,…,255}`; `L = 256`.
* `(x,y)` denotes a pixel coordinate; `H` and `W` are height and width.
* Grayscale arrays have shape `(H,W)`; RGB arrays have shape `(H,W,3)` with
  channel order **R, G, B** at the public algorithm boundary. OpenCV files are
  BGR on disk and converted by `image_io`.
* `Y` denotes BT.601 luminance:
  `Y = 0.299 R + 0.587 G + 0.114 B`.
* Intensity and sharpening cast with
  `np.clip(z, 0, 255).astype(np.uint8)`; this **truncates** toward zero.
  Smoothing and histogram use `np.clip(np.rint(z),0,255)`, which **rounds**.
  Both policies are stated in `formulas.md`.
* Kernel sizes are 3, 5 or 7 for smoothing; sharpening accepts any positive odd
  kernel size for its internal Gaussian.
* Noise functions use the global NumPy RNG; determinism requires a fixed seed.

---

## 4. Relationship to the existing documentation

`docs/math_formulas.md` was added by Member 5 on `origin/dev` and contains a
detailed slicing/thresholding reference. It is preserved as-is. This directory:

* keeps that document as the authoritative Member 5 source;
* documents the remaining algorithm families and core contracts;
* provides independent verification and worked examples for the QA report.

Where the two documents overlap (slicing), the formulas are consistent. If a
future change alters a formula, update both `docs/math_formulas.md` and
`docs/math/formulas.md`.

---

## 5. Reproducing the verification

```bash
python -m pytest tests/test_math_verification.py -v
python -m pytest tests/test_intensity.py tests/test_slicing.py -v
python -m pytest tests/test_histogram.py tests/test_smoothing.py -v
python -m pytest tests/test_sharpening.py tests/test_noise.py -v
python docs/demo/demo.py          # worked-example outputs
```

The worked examples were produced by executing the real functions; they are not
hand-written expected values. The raw output of an independent formula/loop-based
recomputation is saved in `verification-run.txt`. That script compares actual
and expected arrays, reports `max |actual − expected|`, and ends with
`ALL DOCUMENTED MATH EXAMPLES INDEPENDENTLY VERIFIED` only if every check
passes.
