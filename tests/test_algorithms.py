"""Entry point for the DIP automated test suite.

The original stub lived in this single file.  Module 10 split the suite by
concern so failures are easier to locate:

* ``test_intensity.py``       - Member 4 point processing
* ``test_slicing.py``         - Member 5 slicing / thresholding
* ``test_pipeline.py``        - Member 1 pipeline and undo/redo
* ``test_image_io.py``        - Member 1 image loading/saving/CTk conversion
* ``test_gui.py``             - Member 2 window/viewer system tests
* ``test_integration.py``     - cross-module paths
* ``test_math_verification.py`` - independent mathematical checks

Run ``python -m pytest`` from the repository root.
"""
