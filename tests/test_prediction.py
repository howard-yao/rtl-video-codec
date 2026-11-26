import numpy as np
import pytest

from codec.prediction import (
    intra_predict,
    compute_residual,
    reconstruct,
)


TOP = [100, 110, 120, 130]
LEFT = [90, 95, 100, 105]


def test_vertical():
    pred = intra_predict(TOP, LEFT, "vertical")
    expected = np.array([
        [100, 110, 120, 130],
        [100, 110, 120, 130],
        [100, 110, 120, 130],
        [100, 110, 120, 130],
    ])

    np.testing.assert_array_equal(pred, expected)


def test_horizontal():
    pred = intra_predict(TOP, LEFT, "horizontal")
    expected = np.array([
        [90, 90, 90, 90],
        [95, 95, 95, 95],
        [100, 100, 100, 100],
        [105, 105, 105, 105],
    ])

    np.testing.assert_array_equal(pred, expected)


def test_dc():
    pred = intra_predict(TOP, LEFT, "dc")
    np.testing.assert_array_equal(pred, np.full((4, 4), 106))


@pytest.mark.parametrize("mode", ["vertical", "horizontal", "dc"])
def test_lossless_reconstruction(mode):
    rng = np.random.default_rng(42)

    for _ in range(100):
        block = rng.integers(
            0, 256, size=(4, 4), dtype=np.uint8
        )

        pred = intra_predict(TOP, LEFT, mode)
        residual = compute_residual(block, pred)
        reconstructed = reconstruct(pred, residual)

        np.testing.assert_array_equal(reconstructed, block)


def test_signed_residual():
    block = np.array([0, 255], dtype=np.uint8)
    pred = np.array([255, 0], dtype=np.uint8)

    np.testing.assert_array_equal(
        compute_residual(block, pred),
        [-255, 255]
    )


def test_clipping():
    pred = np.array([10, 100, 250])
    residual = np.array([-20, 0, 20])

    np.testing.assert_array_equal(
        reconstruct(pred, residual),
        [0, 100, 255]
    )