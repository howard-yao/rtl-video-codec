import numpy as np

def forward_transform_1d(x):
    x = np.asarray(x, dtype = np.int32)

    if x.shape[-1] != 4:
        raise ValueError("Expected 4 elements in the last axis")

    x0 = x[:, 0]
    x1 = x[:, 1]
    x2 = x[:, 2]
    x3 = x[:, 3]

    s0 = x0 + x3
    s1 = x1 + x2
    s2 = x1 - x2
    s3 = x0 - x3

    y0 = s0 + s1
    y1 = s2 + 2 * s3
    y2 = s0 - s1
    y3 = s3 - 2 * s2

    # If we stack at axis 0 we get CR^T, we had to transpose R in order for each basis(row) of the DCT
    # to correctly apply to each row of the signal.

    # Stacking it transpose the result again, give us CR^T
    return np.stack((y0, y1, y2, y3), axis = 0)

def forward_transform(block):
    block = np.asarray(block, dtype = np.int32)

    if block.shape != (4, 4):
        raise ValueError("Expected a 4x4 block")

    # Return RC^T, where R is the original residual block
    rows = forward_transform_1d(block)

    # return ((CR^T)C^T)T = CRC^T
    # Equivalently, apply DCT on every row of the matrix and transpose it. 
    # Transpose it, apply it again to the columns
    # Transpose the final result back to the row matrix
    return forward_transform_1d(rows)

def inverse_transform_1d(x):
    x = np.asarray(x, dtype = np.int32)

    x0 = x[:, 0]
    x1 = x[:, 1]
    x2 = x[:, 2]
    x3 = x[:, 3]

    s0 = x0 + x2
    s1 = x0 - x2
    s2 = x1 // 2 - x3
    s3 = x1 + x3 // 2

    y0 = s0 + s3
    y1 = s1 + s2
    y2 = s1 - s2
    y3 = s0 - s3

    return np.stack((y0, y1, y2, y3), axis = 0)


# From frequency coefficients to residual values
def inverse_transform(block):
    # For signed operations
    block = np.asarray(block, dtype = np.int32)

    rows = inverse_transform_1d(block)

    # inverse, round and divide, we do it here because we want the matrix remain accurate during inverse transformation
    return (inverse_transform_1d(rows)+32) >> 6

