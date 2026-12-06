"""Unit tests for ``src/core/pipeline.py`` (Module 1 core)."""

from __future__ import annotations

import numpy as np
import pytest

from src.algorithms import intensity
from src.core.pipeline import ImagePipeline


def test_initial_state_is_empty():
    pipeline = ImagePipeline()
    assert pipeline.has_image is False
    assert pipeline.can_undo is False
    assert pipeline.can_redo is False
    assert pipeline.undo() is None
    assert pipeline.redo() is None
    assert pipeline.reset() is None


def test_load_copies_image_and_clears_history(gray_image):
    pipeline = ImagePipeline()
    pipeline.load(gray_image)

    assert pipeline.has_image is True
    assert pipeline.can_undo is False
    assert pipeline.can_redo is False
    np.testing.assert_array_equal(pipeline.original, gray_image)
    np.testing.assert_array_equal(pipeline.current, gray_image)

    # Mutating the caller's array must not affect the pipeline.
    gray_image[0, 0] = 123
    assert pipeline.original[0, 0] == 0
    assert pipeline.current[0, 0] == 0


def test_load_resets_previous_history(gray_image):
    pipeline = ImagePipeline()
    pipeline.load(gray_image)
    pipeline.apply(intensity.negative, step_name="negative")
    assert pipeline.can_undo is True

    pipeline.load(gray_image)
    assert pipeline.can_undo is False
    assert pipeline.can_redo is False
    assert pipeline.history == []


def test_apply_returns_result_and_records_history(gray_image):
    pipeline = ImagePipeline()
    pipeline.load(gray_image)

    result = pipeline.apply(intensity.negative, step_name="negative")

    assert result is pipeline.current
    np.testing.assert_array_equal(result, 255 - gray_image)
    assert pipeline.history == ["negative"]
    assert pipeline.can_undo is True
    assert pipeline.can_redo is False
    # Original is never modified.
    np.testing.assert_array_equal(pipeline.original, gray_image)


def test_apply_uses_function_name_when_step_name_missing(gray_image):
    pipeline = ImagePipeline()
    pipeline.load(gray_image)
    pipeline.apply(intensity.negative)
    assert pipeline.history == ["negative"]


def test_apply_forwards_positional_and_keyword_arguments(gray_image):
    pipeline = ImagePipeline()
    pipeline.load(gray_image)

    pipeline.apply(intensity.gamma_correction, 2.0, step_name="gamma")
    expected = intensity.gamma_correction(gray_image, 2.0)
    np.testing.assert_array_equal(pipeline.current, expected)

    pipeline.load(gray_image)
    pipeline.apply(intensity.gamma_correction, gamma=0.5, step_name="gamma-kw")
    expected = intensity.gamma_correction(gray_image, gamma=0.5)
    np.testing.assert_array_equal(pipeline.current, expected)


def test_apply_does_not_mutate_caller_image(gray_image):
    pipeline = ImagePipeline()
    pipeline.load(gray_image)
    before = gray_image.copy()

    pipeline.apply(intensity.negative)
    np.testing.assert_array_equal(gray_image, before)


def test_apply_protects_current_from_function_mutation(gray_image):
    pipeline = ImagePipeline()
    pipeline.load(gray_image)
    original_current = pipeline.current.copy()

    def mutating_identity(image):
        image[:] = 7
        return image

    pipeline.apply(mutating_identity)
    np.testing.assert_array_equal(pipeline.current, np.full_like(gray_image, 7))
    # Undo must restore the pre-call state, not the mutated buffer.
    pipeline.undo()
    np.testing.assert_array_equal(pipeline.current, original_current)


def test_apply_clips_and_casts_non_uint8_result(gray_image):
    pipeline = ImagePipeline()
    pipeline.load(gray_image)

    def out_of_range(image):
        return image.astype(np.float64) + 300.0

    pipeline.apply(out_of_range)
    assert pipeline.current.dtype == np.uint8
    assert pipeline.current.max() == 255

    pipeline.load(gray_image)

    def below_zero(image):
        return image.astype(np.int32) - 300

    pipeline.apply(below_zero)
    assert pipeline.current.min() == 0


def test_apply_rejects_non_ndarray_without_changing_state(gray_image):
    pipeline = ImagePipeline()
    pipeline.load(gray_image)
    before = pipeline.current.copy()

    with pytest.raises(TypeError):
        pipeline.apply(lambda image: image.tolist())

    np.testing.assert_array_equal(pipeline.current, before)
    assert pipeline.can_undo is False
    assert pipeline.history == []


def test_apply_rejects_shape_change_without_changing_state(gray_image):
    pipeline = ImagePipeline()
    pipeline.load(gray_image)
    before = pipeline.current.copy()

    with pytest.raises(ValueError):
        pipeline.apply(lambda image: image[:1, :])

    np.testing.assert_array_equal(pipeline.current, before)
    assert pipeline.can_undo is False
    assert pipeline.history == []


def test_apply_exception_leaves_state_unchanged(gray_image):
    pipeline = ImagePipeline()
    pipeline.load(gray_image)
    before = pipeline.current.copy()

    def boom(image):
        raise RuntimeError("algorithm failed")

    with pytest.raises(RuntimeError):
        pipeline.apply(boom)

    np.testing.assert_array_equal(pipeline.current, before)
    assert pipeline.can_undo is False
    assert pipeline.history == []


def test_undo_redo_sequence(gray_image):
    pipeline = ImagePipeline()
    pipeline.load(gray_image)

    a = gray_image.copy()
    b = intensity.negative(gray_image)
    c = intensity.negative(b)

    pipeline.apply(intensity.negative, step_name="step-1")
    pipeline.apply(intensity.negative, step_name="step-2")
    np.testing.assert_array_equal(pipeline.current, c)
    assert pipeline.history == ["step-1", "step-2"]

    np.testing.assert_array_equal(pipeline.undo(), b)
    assert pipeline.history == ["step-1"]
    np.testing.assert_array_equal(pipeline.undo(), a)
    assert pipeline.history == []
    assert pipeline.can_undo is False

    np.testing.assert_array_equal(pipeline.redo(), b)
    assert pipeline.history == ["step-1"]
    np.testing.assert_array_equal(pipeline.redo(), c)
    assert pipeline.history == ["step-1", "step-2"]
    assert pipeline.can_redo is False


def test_undo_redo_with_empty_stack_is_noop(gray_image):
    pipeline = ImagePipeline()
    pipeline.load(gray_image)
    np.testing.assert_array_equal(pipeline.undo(), gray_image)
    np.testing.assert_array_equal(pipeline.redo(), gray_image)


def test_new_apply_after_undo_clears_redo(gray_image):
    pipeline = ImagePipeline()
    pipeline.load(gray_image)
    pipeline.apply(intensity.negative, step_name="first")
    pipeline.undo()
    assert pipeline.can_redo is True

    pipeline.apply(intensity.log_transform, step_name="second")
    assert pipeline.can_redo is False
    assert pipeline.history == ["second"]


def test_reset_restores_original_and_clears_history(gray_image):
    pipeline = ImagePipeline()
    pipeline.load(gray_image)
    pipeline.apply(intensity.negative, step_name="negative")

    result = pipeline.reset()
    np.testing.assert_array_equal(result, gray_image)
    np.testing.assert_array_equal(pipeline.current, gray_image)
    assert pipeline.history == []
    assert pipeline.can_redo is False
    assert pipeline.can_undo is True  # reset itself is undoable


def test_undo_after_reset_restores_pre_reset_state(gray_image):
    pipeline = ImagePipeline()
    pipeline.load(gray_image)
    pipeline.apply(intensity.negative, step_name="negative")
    processed = pipeline.current.copy()
    history = pipeline.history.copy()

    pipeline.reset()
    pipeline.undo()

    np.testing.assert_array_equal(pipeline.current, processed)
    assert pipeline.history == history


def test_reset_twice_keeps_original(gray_image):
    pipeline = ImagePipeline()
    pipeline.load(gray_image)
    pipeline.apply(intensity.negative)
    pipeline.reset()
    pipeline.reset()
    np.testing.assert_array_equal(pipeline.current, gray_image)


def test_history_is_a_copy_in_undo_entries(gray_image):
    pipeline = ImagePipeline()
    pipeline.load(gray_image)
    pipeline.apply(intensity.negative, step_name="one")
    pipeline.apply(intensity.negative, step_name="two")
    pipeline.history.append("tampered")
    pipeline.undo()
    # The stored history for the previous state must not contain the tampering.
    assert pipeline.history == ["one"]
