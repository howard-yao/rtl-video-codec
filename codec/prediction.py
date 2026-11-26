import numpy as np

# Intra prediction:
# Use int16 to avoid overflow during the compute
def intra_predict(top, left, mode="dc"):
    top = np.asarray(top, dtype=np.int16)
    left = np.asarray(left, dtype=np.int16)
    n = len(top)

    # Tile the top row down n time (n row) where n = number of elements (square block)
    if mode == "vertical":
        return np.tile(top, (n, 1))

    # Tile the vertical array right by n rows, left[:, None] added an dimension that extends from (4) to (4, 1)
    if mode == "horizontal":
        return np.tile(left[:, None], (1, n))

    # DC neighboring fill the n x n block with average value of all rows/col, + n to round
    if mode == "dc":
        dc = (top.sum() + left.sum() + n) // (2 * n)
        return np.full((n, n), dc, dtype=np.int16)

    raise ValueError("Invalid prediction mode")


# Subtract every value from the block (matrix element wise subtraction), the result is a residual matrix/block
def compute_residual(block, prediction):
    return (block.astype(np.int16) - prediction.astype(np.int16))

# Reconstruct the pixels with prediction and residual matrix, clip to 0 - 255 and store as int 8 or display
def reconstruct(prediction, residual):
    return np.clip(prediction.astype(np.int32) + residual.astype(np.int32), 0, 255).astype(np.uint8)
