#!/usr/bin/env python3
"""Reproducible demonstration of the implemented DIP functionality.

Run from anywhere:

    python docs/demo/demo.py

The script:
* creates deterministic synthetic input images;
* calls the real algorithms and the real ImagePipeline;
* saves every output under docs/demo/examples/outputs/;
* writes the console report to docs/demo/examples/demo-output.txt.

It does NOT simulate missing modules.  Histogram, smoothing, sharpening, noise
and the GUI control/histogram panels are not implemented and are not shown.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.algorithms import intensity, slicing  # noqa: E402
from src.core import image_io  # noqa: E402
from src.core.pipeline import ImagePipeline  # noqa: E402

EXAMPLES = Path(__file__).resolve().parent / "examples"
INPUTS = EXAMPLES / "inputs"
OUTPUTS = EXAMPLES / "outputs"
REPORT = EXAMPLES / "demo-output.txt"


class Reporter:
    """Print to the console and collect the same lines for the log file."""

    def __init__(self) -> None:
        self.lines: list[str] = []

    def __call__(self, message: str = "") -> None:
        print(message)
        self.lines.append(message)

    def write(self) -> None:
        REPORT.write_text("\n".join(self.lines) + "\n", encoding="utf-8")


def make_inputs(report: Reporter) -> dict[str, np.ndarray]:
    """Create deterministic images used by the scenarios."""
    x = np.tile(np.arange(256, dtype=np.uint8), (256, 1))

    gray = x.copy()
    gray[40:120, 40:120] = 30
    gray[140:220, 140:220] = 230

    rgb = np.zeros((256, 256, 3), dtype=np.uint8)
    rgb[..., 0] = x
    rgb[..., 1] = np.flipud(x)
    rgb[..., 2] = 128
    rgb[30:100, 30:100] = (255, 0, 0)
    rgb[30:100, 150:220] = (0, 255, 0)
    rgb[150:220, 30:100] = (0, 0, 255)
    rgb[150:220, 150:220] = (255, 255, 255)

    bimodal = np.full((128, 128), 30, dtype=np.uint8)
    bimodal[32:96, 32:96] = 220

    images = {"gray": gray, "rgb": rgb, "bimodal": bimodal}
    for name, image in images.items():
        path = INPUTS / f"{name}.png"
        image_io.save_image(str(path), image)
        report(f"  input {name:8s} -> {path.relative_to(ROOT)}  shape={image.shape} dtype={image.dtype}")

    return images


def save_pair(name: str, original: np.ndarray, processed: np.ndarray, report: Reporter) -> None:
    """Save the processed image and a side-by-side original|processed image."""
    processed_path = OUTPUTS / f"{name}.png"
    image_io.save_image(str(processed_path), processed)

    pair = np.hstack([original, processed])
    pair_path = OUTPUTS / f"{name}_side_by_side.png"
    image_io.save_image(str(pair_path), pair)

    report(
        f"  {name:24s} -> {processed_path.name:28s} "
        f"min={int(processed.min()):3d} max={int(processed.max()):3d} "
        f"mean={processed.mean():7.2f}"
    )


def scenario_intensity(images: dict[str, np.ndarray], report: Reporter) -> None:
    report("\n" + "=" * 78)
    report("SCENARIO 1 - Intensity transforms on grayscale (Member 4)")
    report("=" * 78)
    gray = images["gray"]

    results = {
        "gray_negative": intensity.negative(gray),
        "gray_log": intensity.log_transform(gray),
        "gray_gamma_0_5": intensity.gamma_correction(gray, 0.5),
        "gray_gamma_2_0": intensity.gamma_correction(gray, 2.0),
        "gray_contrast_stretch": intensity.contrast_stretching(
            gray, r1=50, r2=200, s1=30, s2=220
        ),
    }
    for name, result in results.items():
        save_pair(name, gray, result, report)

    report("\n  Formula checks on a 1x5 probe [0, 64, 128, 192, 255]:")
    probe = np.array([[0, 64, 128, 192, 255]], dtype=np.uint8)
    report(f"    negative             = {intensity.negative(probe).tolist()}")
    report(f"    log                  = {intensity.log_transform(probe).tolist()}")
    report(f"    gamma(0.5)           = {intensity.gamma_correction(probe, 0.5).tolist()}")
    report(f"    gamma(2.0)           = {intensity.gamma_correction(probe, 2.0).tolist()}")


def scenario_rgb(images: dict[str, np.ndarray], report: Reporter) -> None:
    report("\n" + "=" * 78)
    report("SCENARIO 2 - RGB luminance handling and its documented limitation")
    report("=" * 78)
    rgb = images["rgb"]

    neg = intensity.negative(rgb)
    gamma = intensity.gamma_correction(rgb, 0.5)
    save_pair("rgb_negative", rgb, neg, report)
    save_pair("rgb_gamma_0_5", rgb, gamma, report)

    y_in = 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]
    y_out = 0.299 * neg[..., 0] + 0.587 * neg[..., 1] + 0.114 * neg[..., 2]
    report("\n  RGB negative is applied to luminance only (README Rule 4).")
    report("  For saturated colours, RGB gamut clipping means Y_out != 255 - Y_in:")
    report(f"    mean Y_in={y_in.mean():7.3f}  mean Y_out={y_out.mean():7.3f}  "
           f"mean(Y_in+Y_out)={np.mean(y_in + y_out):7.3f}")
    report("  Neutral pixels are exact within rounding; see docs/math/examples.md.")


def scenario_slicing(images: dict[str, np.ndarray], report: Reporter) -> None:
    report("\n" + "=" * 78)
    report("SCENARIO 3 - Slicing, bit planes and thresholding (Member 5)")
    report("=" * 78)
    gray = images["gray"]
    bimodal = images["bimodal"]

    save_pair("slice_binary_80_160", gray, slicing.intensity_slice(gray, 80, 160, "binary"), report)
    save_pair("slice_preserve_80_160", gray, slicing.intensity_slice(gray, 80, 160, "preserve"), report)
    save_pair("bitplane_7", gray, slicing.extract_bit_plane(gray, 7), report)
    save_pair("bitplane_5", gray, slicing.extract_bit_plane(gray, 5), report)
    save_pair("reconstruct_7_6_5", gray, slicing.reconstruct_from_planes(gray, [7, 6, 5]), report)
    save_pair("global_threshold_127", gray, slicing.global_threshold(gray, 127), report)
    save_pair("adaptive_threshold", gray, slicing.adaptive_threshold(gray, 11, 2.0), report)
    save_pair("otsu_gray", gray, slicing.otsu_threshold(gray), report)
    save_pair("otsu_bimodal", bimodal, slicing.otsu_threshold(bimodal), report)

    report("\n  Bit-plane identity check on 181 = 10110101_2:")
    value = np.array([[181]], dtype=np.uint8)
    planes = [int(slicing.extract_bit_plane(value, k)[0, 0] // 255) for k in range(8)]
    report(f"    bits (k=0..7) = {planes}")
    report(f"    reconstruct [7,5] = {int(slicing.reconstruct_from_planes(value, [7, 5])[0, 0])}")
    report(f"    reconstruct all  = {int(slicing.reconstruct_from_planes(value, range(8))[0, 0])}")


def scenario_pipeline(images: dict[str, np.ndarray], report: Reporter) -> None:
    report("\n" + "=" * 78)
    report("SCENARIO 4 - Pipeline chaining, undo, redo and reset (Member 1)")
    report("=" * 78)
    gray = images["gray"]
    pipeline = ImagePipeline()
    pipeline.load(gray)
    report(f"  load: history={pipeline.history} can_undo={pipeline.can_undo}")

    pipeline.apply(intensity.gamma_correction, 0.5, step_name="gamma(0.5)")
    report(f"  apply gamma: history={pipeline.history} shape={pipeline.current.shape}")
    pipeline.apply(slicing.global_threshold, 127, step_name="global_threshold(127)")
    report(f"  apply threshold: history={pipeline.history} unique={np.unique(pipeline.current).tolist()}")
    pipeline.apply(intensity.negative, step_name="negative")
    report(f"  apply negative: history={pipeline.history}")

    undone = pipeline.undo()
    report(f"  undo: history={pipeline.history} unique={np.unique(undone).tolist()}")
    undone = pipeline.undo()
    report(f"  undo: history={pipeline.history} (back to gamma output)")
    redone = pipeline.redo()
    report(f"  redo: history={pipeline.history} unique={np.unique(redone).tolist()}")

    reset = pipeline.reset()
    report(f"  reset: history={pipeline.history} equals_original={np.array_equal(reset, gray)}")


def scenario_io(images: dict[str, np.ndarray], report: Reporter) -> None:
    report("\n" + "=" * 78)
    report("SCENARIO 5 - Real file I/O roundtrip (Member 1)")
    report("=" * 78)
    rgb = images["rgb"]
    processed = intensity.gamma_correction(rgb, 0.5)
    path = OUTPUTS / "io_roundtrip.png"
    image_io.save_image(str(path), processed)
    reloaded = image_io.load_image(str(path))
    report(f"  saved: {path.relative_to(ROOT)}")
    report(f"  reloaded shape={reloaded.shape} dtype={reloaded.dtype}")
    report(f"  exact roundtrip: {np.array_equal(processed, reloaded)}")
    report(f"  info: {image_io.get_image_info(reloaded)}")


def main() -> int:
    INPUTS.mkdir(parents=True, exist_ok=True)
    OUTPUTS.mkdir(parents=True, exist_ok=True)

    report = Reporter()
    report("Spatial Domain Image Enhancement Studio - QA demo")
    report(f"Python {sys.version.split()[0]}, NumPy {np.__version__}")
    report(f"Repository: {ROOT}")
    report(f"Outputs:    {OUTPUTS}")
    report("\nCreating deterministic inputs...")
    images = make_inputs(report)

    scenario_intensity(images, report)
    scenario_rgb(images, report)
    scenario_slicing(images, report)
    scenario_pipeline(images, report)
    scenario_io(images, report)

    report("\n" + "=" * 78)
    report("DEMO COMPLETE")
    report("=" * 78)
    report("Implemented and demonstrated: intensity, slicing, bit planes, global/Otsu/")
    report("adaptive thresholding, pipeline undo/redo/reset, 8-bit image I/O.")
    report("NOT demonstrated because not implemented: histogram processing, smoothing,")
    report("sharpening, noise/denoising, GUI control panel and live histogram panel.")
    report(f"\nFull log: {REPORT.relative_to(ROOT)}")

    report.write()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
