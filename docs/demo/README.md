# DIP Project Demonstration

**Module 10 deliverable**  
**Date:** 2026-12-06  
**Scope:** only functionality that actually exists in the repository.

---

## 1. What this demo shows

The demo executes the real implementation, not hardcoded results:

* grayscale intensity transforms: negative, log, gamma 0.5 / 2.0, contrast
  stretching;
* RGB luminance handling and its documented gamut limitation;
* intensity slicing (binary and preserve), bit-plane extraction/reconstruction,
  global thresholding, Otsu thresholding, adaptive local-mean thresholding;
* `ImagePipeline` chaining, undo, redo and reset;
* real 8-bit PNG save/load roundtrip.

The GUI shell is exercised separately by the automated GUI/system tests and by a
manual walkthrough of the real CustomTkinter window (`python main.py`: open,
save, reset, undo/redo, theme, viewer).

## 2. What this demo does **not** show

The following are not implemented (0-byte files) and are not simulated:

* histogram equalization / matching / CLAHE;
* box, Gaussian, median, min/max smoothing;
* Laplacian, unsharp masking, high-boost, Sobel/Prewitt sharpening;
* salt-and-pepper, Gaussian, speckle noise and denoising;
* GUI parameter sliders, tabs, Apply buttons and live histograms.

The GUI window shows placeholders for the missing control/histogram panels. No
fake sliders or precomputed “successful” outputs are used.

---

## 3. Clean-environment setup

Requirements: Python 3.10+ (tested with 3.13.5), a working Tk display for the
GUI walkthrough.

```bash
# from the repository root
python -m venv venv

# Windows
venv\Scripts\activate
# macOS/Linux
# source venv/bin/activate

pip install -r requirements.txt
```

Dependencies (from `requirements.txt`): `customtkinter`, `numpy`,
`opencv-python`, `Pillow`, `matplotlib`, `pytest`.

---

## 4. Run the automated demo

```bash
python docs/demo/demo.py
```

The script is location-independent: it resolves the repository root from its
own path, so it can be run from any working directory.

### Generated files

```text
docs/demo/examples/
├── inputs/
│   ├── gray.png          # 256x256 gradient + dark/bright blocks
│   ├── rgb.png           # 256x256 RGB gradient + primary colour blocks
│   └── bimodal.png       # 128x128, values 30 and 220
├── outputs/
│   ├── gray_negative.png
│   ├── gray_log.png
│   ├── gray_gamma_0_5.png
│   ├── gray_gamma_2_0.png
│   ├── gray_contrast_stretch.png
│   ├── rgb_negative.png
│   ├── rgb_gamma_0_5.png
│   ├── slice_binary_80_160.png
│   ├── slice_preserve_80_160.png
│   ├── bitplane_7.png
│   ├── bitplane_5.png
│   ├── reconstruct_7_6_5.png
│   ├── global_threshold_127.png
│   ├── adaptive_threshold.png
│   ├── otsu_gray.png
│   ├── otsu_bimodal.png
│   ├── io_roundtrip.png
│   └── *_side_by_side.png
├── demo-output.txt       # exact report written by the script
└── demo-console.txt      # console capture from the executed run
```

All images are generated deterministically (no random seed, no network, no
external dataset).

### Expected key output

```text
negative             = [[255, 191, 127, 63, 0]]
log                  = [[0, 191, 223, 242, 255]]
gamma(0.5)           = [[0, 127, 180, 221, 255]]
gamma(2.0)           = [[0, 16, 64, 144, 255]]

bits (k=0..7)        = [1, 0, 1, 0, 1, 1, 0, 1]
reconstruct [7,5]    = 160
reconstruct all      = 181

reset: history=[] equals_original=True
exact roundtrip: True
```

The full actual log is in `examples/demo-output.txt`.

---

## 5. GUI walkthrough (manual)

Start the real application:

```bash
python main.py
```

Implemented actions:

1. **Open** — choose `docs/demo/examples/inputs/gray.png` or `rgb.png`.
   The original and processed panels show the image; the status bar shows
   dimensions, mode and history.
2. **Save** — save the current (processed) image as PNG/JPEG/TIFF/BMP.
3. **Reset** — restore the originally opened image.
4. **Undo / Redo** — available after operations; initially disabled.
5. **Theme** — toggle dark/light.
6. **Zoom + / − / Fit** — zoom label changes; note the known >100% rendering
   limitation (BUG-04).
7. **Close** — window closes cleanly.

What you will **not** see: algorithm tabs, sliders, Apply buttons, or live
histograms. The left and right panels contain placeholders because Member 3's
`control_panel.py` and `histogram_panel.py` are empty. Algorithms are exercised
through the demo script and through the programmatic `apply_operation` adapter.

### Demonstrating an algorithm in the GUI shell without controls

The adapter is real and tested:

```python
from src.gui.app import DIPStudioApp
from src.algorithms import intensity

app = DIPStudioApp()
app.withdraw()
app.pipeline.load(app.pipeline.original)  # after opening an image via the GUI
# app.apply_operation(intensity.negative, step_name="negative")
app.mainloop()
```

The automated GUI test `tests/test_gui.py::test_apply_operation_undo_redo` does
exactly this with a real image and verifies the viewer/status/undo state.

---

## 6. Reproducing the test evidence

```bash
python -m pytest -q -rxX
python -m pytest --junitxml=docs/qa/test-results.xml
```

Expected on the QA branch: **203 passed, 1 xfailed** (known zoom defect). See
`docs/qa/test-results.md` for details.

---

## 7. Troubleshooting

| Problem | Cause / solution |
|---|---|
| `ModuleNotFoundError: customtkinter` | Activate the virtual environment and `pip install -r requirements.txt`. |
| `TclError: no display name` | The GUI needs a desktop display; run the demo script (headless-friendly) or use a machine with Tk. |
| `TclError` about `init.tcl`/`tk.tcl` | The Python Tcl/Tk installation is incomplete; reinstall Python with Tcl/Tk support. |
| `cv2.error` on save | Check that the output directory exists and the extension is supported. |
| Demo output path not found | Run from the repository root; the script also resolves paths relative to itself. |
| Console shows odd characters | The demo uses ASCII in its report; docs use Unicode. Set the terminal to UTF-8 if needed. |

---

## 8. Honest scope statement

This is a demonstration of the **implemented** subset of the DIP project. It is
not a demonstration of the complete README feature list. The missing modules are
listed in `docs/qa/module-status-report.md` and are marked NOT IMPLEMENTED; no
expected behaviour is presented as an existing feature.
