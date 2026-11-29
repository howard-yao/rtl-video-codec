import numpy as np

B = 4

# Zig Zag scan order for a 4x4 block
ZIGZAG = (
    (0, 0),
    (0, 1), (1, 0),
    (2, 0), (1, 1), (0, 2),
    (0, 3), (1, 2), (2, 1), (3, 0),
    (3, 1), (2, 2), (1, 3),
    (2, 3), (3, 2),
    (3, 3),
)


def zigzag_scan(block):
    """Scan a 4x4 coefficient block in zigzag order."""

    block = np.asarray(block)

    if block.shape != (B, B):
        raise ValueError("Expected a 4x4 block")

    return np.array(
        [block[y, x] for y, x in ZIGZAG],
        dtype=np.int32
    )


def inverse_zigzag(sequence):
    """Restore a coefficient block from its zigzag sequence."""

    if len(sequence) != B * B:
        raise ValueError("Invalid sequence length")

    block = np.zeros((B, B), dtype=np.int32)

    for (y, x), value in zip(ZIGZAG, sequence):
        block[y, x] = value

    return block

# Run Length Encoder
# The idea of rle encode is to compress the information by only represents the index and values of non-zero elements
# 'run' : The # of consecutive zeros appear before the non-zero coefficient
def rle_encode(sequence):
    """Encode nonzero coefficients as (zero run, level) pairs."""

    pairs = []
    run = 0

    for value in sequence:
        if value == 0:
            run += 1
        else:
            pairs.append((run, int(value)))
            run = 0

    return pairs

def rle_decode(pairs):
    """Restore a 16-element coefficient sequence."""

    sequence = []

    for run, level in pairs:
        sequence.extend([0] * run)
        sequence.append(level)

    # Restore trailing zeros
    sequence.extend([0] * (B * B - len(sequence)))

    return np.asarray(sequence, dtype=np.int32)

# Combine RLE and zigzag
def encode_coefficients(block):
    sequence = zigzag_scan(block)
    return rle_encode(sequence)


def decode_coefficients(pairs):
    sequence = rle_decode(pairs)
    return inverse_zigzag(sequence)


# Exp Colomb's algorithm
def signed_to_unsigned(value):
    value = int(value)

    return 2 * value - 1 if value > 0 else -2 * value


def unsigned_to_signed(value):
    if value % 2 == 1:
        return (value + 1) // 2

    return -(value // 2)


def write_block(writer, block):
    """Encode a quantized coefficient block."""

    pairs = encode_coefficients(block)

    write_ue(writer, len(pairs))

    for run, level in pairs:
        write_ue(writer, run)
        write_se(writer, level)


def read_block(reader):
    """Decode a quantized coefficient block."""

    count = read_ue(reader)

    if count > B * B:
        raise ValueError("Invalid coefficient count")

    pairs = []

    for _ in range(count):
        run = read_ue(reader)
        level = read_se(reader)

        pairs.append((run, level))

    return decode_coefficients(pairs)

def write_ue(writer, value):
    """Write an unsigned Exp-Golomb code."""

    value = int(value)

    if value < 0:
        raise ValueError("Expected a nonnegative integer")

    code = value + 1
    k = code.bit_length() - 1

    # Write the zero prefix
    writer.write_bits(0, k)

    # Write the binary representation
    writer.write_bits(code, k + 1)


def read_ue(reader):
    """Read an unsigned Exp-Golomb code."""

    k = 0

    # Count leading zeros
    while reader.read_bit() == 0:
        k += 1

    # Restore the leading one and remaining bits
    code = (1 << k) | reader.read_bits(k)

    return code - 1


def write_se(writer, value):
    """Write a signed Exp-Golomb code."""

    write_ue(writer, signed_to_unsigned(value))


def read_se(reader):
    """Read a signed Exp-Golomb code."""

    return unsigned_to_signed(read_ue(reader))