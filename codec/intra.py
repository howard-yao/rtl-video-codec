import numpy as np
from dataclasses import dataclass

from codec.prediction import (
    intra_predict,
    compute_residual,
    reconstruct,
)

from codec.transform import (
    forward_transform,
    inverse_transform,
)

from codec.quantization import (
    quantize,
    dequantize,
)


B = 4
MODES = ("dc", "vertical", "horizontal")

@dataclass
class IntraFrame:
    shape: tuple
    qp: int
    modes: np.ndarray
    levels: np.ndarray

# x and y are the pixel coordinates of the block
def available_modes(y, x):
    # We can always use DC
    modes = [0]

    # We can use vertical prediction when top row exist
    if y > 0:
        modes.append(1)

    # We can use horizontal prediction when left col exist
    if x > 0:
        modes.append(2)

    # return available options
    return modes

# Geneate a prediction block at x and y using the near reference block and mode

# mode is a integer key to the operation wish to exercise
# y and x should the row & col of the starting pixel of each block(top left pixel)
def predict_block(recon, y, x, mode):
    if mode not in available_modes(y, x):
        raise ValueError("Invalid Prediction Mode")

    # Recover the top referece vector
    top = recon[y-1, x:x+B] if y > 0 else None
    left = recon[y:y+B, x-1] if x > 0 else None

    if top is None and left is None:
        top = left = np.full(B, 128, dtype = np.int16)
    elif top is None:
        top = left
    elif left is None:
        left = top

    return intra_predict(top, left, MODES[mode])


# block is the ground truth block clip from the original image section
def select_mode(block, recon, y, x):
    """Use SAD algorithm to select the best mode"""

    best_score = float('inf')
    for mode in available_modes(y, x):
        prediction = predict_block(recon, y, x, mode)
        residual = compute_residual(block, prediction)

        score = np.abs(residual).sum()
        if score < best_score:
            best_mode = mode
            best_prediction = prediction
            best_score = score
            best_residual = residual

    # We will ultimately transfer the residual and the prediction mode
    return best_mode, best_prediction, best_residual
    

# levels is the quantized representation of the coefficient
def reconstruct_block(prediction, levels, qp):
    """Reconstruct a pixel block from its prediction and quantized coefficients."""
    coeff = dequantize(levels, qp)
    residual = inverse_transform(coeff)

    return reconstruct(prediction, residual)

def encode_intra_frame(frame, qp, backend = None):
    # Extract 4 x 4 blocks from the frame
    frame = np.asarray(frame)

    h, w = frame.shape

    pad_h = -h % B
    pad_w = -w % B

    padded = np.pad(frame, ((0, pad_h), (0, pad_w)), mode="edge")

    bh = padded.shape[0] // B
    bw = padded.shape[1] // B

    recon = np.zeros_like(padded)
    modes = np.zeros((bh, bw), dtype = np.uint8)
    levels = np.zeros((bh, bw, B, B), dtype = np.int32)

    for by in range(bh):
        for bx in range(bw):
            y, x = by * B, bx * B

            block = padded[y:y+B, x:x+B]

            if backend is None:

                mode, prediction, residual = select_mode(block, recon, y, x)

                coeff = forward_transform(residual)
                level = quantize(coeff, qp)

                reconstructed = reconstruct_block(prediction, level, qp)

            else:
                # Extract reconstructed neighboring pixels
                top = recon[y-1, x:x+B] if y > 0 else None
                left = recon[y:y+B, x-1] if x > 0 else None

                # RTL block encoder
                result = backend.encode_block(
                    original=block,
                    qp=qp,
                    is_inter=False,
                    top=top,
                    left=left
                )

                mode = result.mode
                level = result.levels
                reconstructed = result.reconstructed

            modes[by, bx] = mode
            levels[by, bx] = level

            recon[y:y+B, x:x+B] = reconstructed

    encoded = IntraFrame(
        shape = (h, w),
        qp = qp,
        modes = modes,
        levels = levels
    )

    return encoded, recon[:h, :w]

# We want to reconstruct the image with only the encoded information
def decode_intra_frame(encoded):
    
    h, w = encoded.shape
    qp = encoded.qp
    bh, bw = encoded.modes.shape 

    recon = np.zeros((h+(-h % B), w+(-w % B)), dtype = np.uint8)

    for dy in range(bh):
        for dx in range(bw):
            y, x = dy * B, dx * B
            level = encoded.levels[dy, dx]
            mode = encoded.modes[dy, dx]

            prediction = predict_block(recon, y, x, mode)

            recon[y:y+B, x:x+B] = reconstruct_block(prediction, level, qp)

    return recon[:h, :w]

            


    


