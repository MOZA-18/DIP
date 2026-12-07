from pathlib import Path
import sys

from PIL import Image
import numpy as np

# Add the project root so this script works when run from src/algorithms.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.algorithms.histogram import (
    clahe,
    compute_histogram,
    histogram_equalization,
    histogram_matching,
)

# Set these to image filenames inside the project's images folder.
image_path = PROJECT_ROOT / "images" / "test_image.png"
reference_path = PROJECT_ROOT / "images" / "reference_image.png"

image = np.array(Image.open(image_path).convert("RGB"), dtype=np.uint8)
hist, cdf = compute_histogram(image)
equalized = histogram_equalization(image)
locally_equalized = clahe(image)

Image.fromarray(equalized).save(PROJECT_ROOT / "images" / "test_image_equalized.png")
Image.fromarray(locally_equalized).save(PROJECT_ROOT / "images" / "test_image_clahe.png")
print("Saved: images/test_image_equalized.png")
print("Saved: images/test_image_clahe.png")
print(f"Histogram: {hist.shape[0]} bins; CDF ends at {cdf[-1]:.1f}")

# Matching uses another image as its target distribution.
if reference_path.exists():
    reference = np.array(Image.open(reference_path).convert("RGB"), dtype=np.uint8)
    matched = histogram_matching(image, reference)
    Image.fromarray(matched).save(PROJECT_ROOT / "images" / "test_image_matched.png")
    print("Saved: images/test_image_matched.png")
else:
    print("Skipped histogram matching: add images/reference_image.png to use as the reference.")
