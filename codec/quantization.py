import numpy as np


# Forward quantization multiplication factors
# MF are pre-computed look-up table, rach row represent Qp % 6, each row has 3 different normalize factor
# MF = round(PF/Qstep * 2^15), where PF is the normalization factor of the matrix, and Qstep = 2^(Qp//6) * Qstep(Qp % 6)
# We account for the 2^(Qp // 6) on the later stage
MF = np.array([
    [13107, 8066, 5243],
    [11916, 7490, 4660],
    [10082, 6554, 4194],
    [ 9362, 5825, 3647],
    [ 8192, 5243, 3355],
    [ 7282, 4559, 2893],
], dtype=np.int32)


# Inverse quantization scaling factors
# round(Qstep * 1/PF * 2^6)
V = np.array([
    [10, 13, 16],
    [11, 14, 18],
    [13, 16, 20],
    [14, 18, 23],
    [16, 20, 25],
    [18, 23, 29],
], dtype=np.int32)


# Scaling factor index for each coefficient position
# Position mask from the linear transform basis
POSITION = np.array([
    [0, 1, 0, 1],
    [1, 2, 1, 2],
    [0, 1, 0, 1],
    [1, 2, 1, 2],
], dtype=np.int32)


def quantize(coeff, qp):
    coeff = np.asarray(coeff, dtype=np.int64)

    if coeff.shape != (4, 4):
        raise ValueError("Expected a 4x4 block")

    if not isinstance(qp, (int, np.integer)) or not 0 <= qp <= 51:
        raise ValueError("Expected integer QP in [0, 51]")

    # Decompose QP into LUT index and scaling exponent
    k, r = divmod(qp, 6)

    mf = MF[r][POSITION]
    # Divide base 2^15 * additional Qstep components, that is 2^(Qp // 6)
    qbits = 15 + k

    # Round-to-nearest before fixed-point truncation
    offset = 1 << (qbits - 1)

    # use abs to accomandate signed shift
    magnitude = (np.abs(coeff) * mf + offset) >> qbits

    return magnitude * np.sign(coeff)


def dequantize(coeff, qp):
    coeff = np.asarray(coeff, dtype=np.int64)

    if coeff.shape != (4, 4):
        raise ValueError("Expected a 4x4 block")

    if not isinstance(qp, (int, np.integer)) or not 0 <= qp <= 51:
        raise ValueError("Expected integer QP in [0, 51]")

    k, r = divmod(qp, 6)

    # Combine inverse quantization and inverse transform scaling
    v = V[r][POSITION]

    return (coeff * v) << k