# Mathematical Documentation — DIP Project

**Module 10 deliverable**  
**Date:** 2026-12-06  
**Scope:** only the algorithms that are actually implemented in the repository.

---

## 1. What is documented here

| Document | Contents |
|---|---|
| [`formulas.md`](formulas.md) | Consolidated formula reference for intensity transforms, slicing, thresholding, pipeline state and I/O conventions |
| [`mathematical-verification.md`](mathematical-verification.md) | Independent verification method, numerical accuracy, complexity, limitations and test evidence |
| [`examples.md`](examples.md) | Step-by-step worked examples with actual program output |
| [`verification-run.txt`](verification-run.txt) | Raw output of an independent recomputation of the documented examples |
| [`../math_formulas.md`](../math_formulas.md) | Existing Member 5 reference for slicing/thresholding (preserved, not overwritten) |
| [`../task5_slicing.md`](../task5_slicing.md) | Existing Member 5 developer/integration guide (preserved) |

---

## 2. Implemented mathematical scope

The following operations exist in code and are verified:

* **Intensity** (`src/algorithms/intensity.py`): image negative, logarithmic
  transform, power-law/gamma correction, piecewise-linear contrast stretching;
  grayscale and RGB via BT.601 luminance.
* **Slicing** (`src/algorithms/slicing.py`): intensity/grey-level slicing,
  bit-plane extraction and reconstruction, global thresholding, Otsu
  thresholding, adaptive local-mean thresholding.
* **Core** (`src/core/pipeline.py`, `src/core/image_io.py`): state transitions
  for apply/undo/redo/reset, RGB↔BGR file convention, CTkImage scaling.

The following are **not** documented mathematically because they are not
implemented (0-byte files): histogram equalization/matching/CLAHE, box/Gaussian/
median/min/max smoothing, Laplacian/unsharp/high-boost/Sobel/Prewitt sharpening,
salt-and-pepper/Gaussian/speckle noise, adaptive median and bilateral filters.
No formulas or expected results are invented for them.

---

## 3. Conventions

* Images are 8-bit unsigned integers: `r(x,y) ∈ {0,1,…,255}`; `L = 256`.
* `(x,y)` denotes a pixel coordinate; `H` and `W` are height and width.
* Grayscale arrays have shape `(H,W)`; RGB arrays have shape `(H,W,3)` with
  channel order **R, G, B** at the public algorithm boundary. OpenCV files are
  BGR on disk and converted by `image_io`.
* `Y` denotes BT.601 luminance:
  `Y = 0.299 R + 0.587 G + 0.114 B`.
* The implementation computes in `float32`/`float64` and casts to `uint8` with
  `np.clip(z, 0, 255).astype(np.uint8)`. The cast **truncates** toward zero
  (it does not round); this is documented in the verification report and can
  cause a difference of at most one grey level from an ideal rounded result.
* `Q(z)` below denotes this quantisation:
  `Q(z) = clip(floor(z), 0, 255)` for `z ≥ 0` (NumPy truncation for positive
  values).

---

## 4. Relationship to the existing documentation

`docs/math_formulas.md` was added by Member 5 on `origin/dev` and contains a
detailed slicing/thresholding reference. It is preserved as-is. This directory:

* keeps that document as the authoritative Member 5 source;
* adds the missing intensity-transform and core/I/O mathematics;
* provides independent verification and worked examples for the QA report.

Where the two documents overlap (slicing), the formulas are consistent. If a
future change alters a formula, update both `docs/math_formulas.md` and
`docs/math/formulas.md`.

---

## 5. Reproducing the verification

```bash
python -m pytest tests/test_math_verification.py -v
python -m pytest tests/test_intensity.py tests/test_slicing.py -v
python docs/demo/demo.py          # worked-example outputs
```

The worked examples in `examples.md` were produced by executing the real
functions; they are not hand-written expected values. The raw output of an
independent formula-based recomputation is saved in `verification-run.txt`.
