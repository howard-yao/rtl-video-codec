import numpy as np
from dataclasses import dataclass

from codec.prediction import compute_residual
from codec.transform import forward_transform
from codec.quantization import quantize
from codec.intra import reconstruct_block

B = 4
RADIUS = 4

@dataclass
class InterFrame:
    shape: tuple
    qp: int
    motion_vectors: np.ndarray
    levels: np.ndarray


def motion_compensate(reference, y, x, dy, dx):
    ref_y = y + dy
    ref_x = x + dx

    h, w = reference.shape

    if not (0 <= ref_y <= h - B and 0 <= ref_x <= w - B):
        raise ValueError("Invalid motion vector")

    return reference[ref_y:ref_y+B, ref_x:ref_x+B]

# We want to construct a map of motion vectors for every block in the image
# Such that we can reconstruct the next frame by purely shifting the previously reconstructed frame
def motion_estimate(block, reference, y, x, radius = RADIUS):
    
    h, w = reference.shape
    best_score = float('inf')

    for dy in range(-radius, radius+1):
        for dx in range(-radius, radius+1):
            try:
                reference_block = motion_compensate(reference, y, x, dy, dx)
            except ValueError:
                continue

            residual = compute_residual(block, reference_block)
            score = np.abs(residual).sum()

            if score <= best_score:
                best_score = score
                best_vector = (dy, dx)
                best_reference = reference_block
                best_residual = residual
                

    return best_vector, best_reference, best_residual

"Frame is the ground-truth clip of the original frame, reference is the reconstructed previous frame"
"Return the reconstructed frame, and motion vector map and residual map"
def encode_inter_frame(frame, reference, qp, backend = None):
    "Encode the block's motion vector and associated residual levels (quantized residual)"
    "Assume the refrence has the same dimension as the frame (adjacent frames has the same resolution)"
    frame = np.asarray(frame)
    reference = np.asarray(reference)

    if reference.shape != frame.shape:
        raise ValueError("Dimension Mismatch")

    h, w = frame.shape

    pad_h = (-h) % B
    pad_w = (-w) % B

    padding = ((0, pad_h), (0, pad_w))

    padded_frame = np.pad(frame, padding, mode="edge")
    padded_reference = np.pad(reference, padding, mode="edge")

    # Extend the reference frame for fixed-size search windows
    if backend is not None:
        extended_reference = np.pad(
            padded_reference,
            ((RADIUS, RADIUS), (RADIUS, RADIUS)),
            mode="constant",
            constant_values=0
        )

    ref_h, ref_w = padded_reference.shape

    bh = padded_frame.shape[0] // B
    bw = padded_frame.shape[1] // B

    recon = np.zeros((bh * B, bw * B), dtype=np.uint8)
    motion_vectors = np.zeros((bh, bw, 2), dtype=np.int16)
    levels = np.zeros((bh, bw, B, B), dtype=np.int32)

    for by in range(bh):
        for bx in range(bw):
            y, x = by * B, bx * B

            block = padded_frame[y:y+B, x:x+B]

            if backend is None:
                # Python golden model
                motion_vector, prediction, residual = motion_estimate(
                    block, padded_reference, y, x
                )

                coeff = forward_transform(residual)
                level = quantize(coeff, qp)
                reconstructed = reconstruct_block(
                    prediction, level, qp
                )

            else:
                # Prepare reference window and validity mask
                window, candidate_valid = prepare_search_window(
                    extended_reference,
                    y, x,
                    ref_h, ref_w
                )

                # RTL motion estimation and block encoding
                result = backend.encode_block(
                    original=block,
                    qp=qp,
                    is_inter=True,
                    window=window,
                    candidate_valid=candidate_valid
                )

                motion_vector = (result.dy, result.dx)
                level = result.levels
                reconstructed = result.reconstructed

            # Store block encoding results
            motion_vectors[by, bx] = motion_vector
            levels[by, bx] = level
            recon[y:y+B, x:x+B] = reconstructed

    encoded = InterFrame(
        shape=(h, w),
        qp=qp,
        motion_vectors=motion_vectors,
        levels=levels
    )

    return encoded, recon[:h, :w]

# reconstruct the image with the full reference frame and encoded information
def decode_inter_frame(encoded, reference):
    h, w = encoded.shape
    qp = encoded.qp

    bh, bw, _ = encoded.motion_vectors.shape

    recon = np.zeros((bh * B, bw * B), dtype = np.uint8)

    padded_reference = np.pad(reference, ((0, (-h)%B), (0, (-w)%B)), mode = 'edge')

    for by in range(bh):
        for bx in range(bw):
            y, x = by * B, bx * B
            level = encoded.levels[by, bx]
            dy, dx = encoded.motion_vectors[by, bx]
            prediction = motion_compensate(padded_reference, y, x, dy, dx)

            recon[y:y+B, x:x+B] = reconstruct_block(prediction, level, qp)

    return recon[:h, :w]

def prepare_search_window(extended_reference, y, x, h, w):
    radius = RADIUS
    window_size = B + 2 * radius

    # Extract local reference window
    window = extended_reference[
        y:y+window_size,
        x:x+window_size
    ]

    # Candidate coordinates in the reference frame
    offsets = np.arange(-radius, radius + 1)

    ys = y + offsets
    xs = x + offsets

    valid_y = (ys >= 0) & (ys <= h - B)
    valid_x = (xs >= 0) & (xs <= w - B)

    candidate_valid = (
        valid_y[:, None] & valid_x[None, :]
    )

    return window, candidate_valid



