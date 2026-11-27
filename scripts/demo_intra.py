import cv2
import numpy as np
import matplotlib.pyplot as plt

from codec.intra import encode_intra_frame, decode_intra_frame

def encode_color_frame(frame, qp):
    # Convert BGR to YCrCb (OpenCV channel order)
    ycrcb = cv2.cvtColor(frame, cv2.COLOR_BGR2YCrCb)

    channels = cv2.split(ycrcb)

    encoded_channels = []

    for channel in channels:
        encoded, _ = encode_intra_frame(channel, qp)
        encoded_channels.append(encoded)

    return encoded_channels


def decode_color_frame(encoded_channels):
    channels = []

    for encoded in encoded_channels:
        decoded = decode_intra_frame(encoded)
        channels.append(decoded)

    ycrcb = cv2.merge(channels)

    return cv2.cvtColor(ycrcb, cv2.COLOR_YCrCb2BGR)
    

def psnr(original, reconstructed):
    error = original.astype(float) - reconstructed.astype(float)
    mse = np.mean(error ** 2)

    if mse == 0:
        return float("inf")

    return 10 * np.log10(255 ** 2 / mse)


frame = cv2.imread("assets/Star.jpg", cv2.IMREAD_COLOR)

if frame is None:
    raise ValueError("Failed to load input image")

qps = [12, 24, 36, 48]

fig, axes = plt.subplots(1, len(qps) + 1, figsize=(16, 4))

axes[0].imshow(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
axes[0].set_title("Original")
axes[0].axis("off")

for ax, qp in zip(axes[1:], qps):
    encoded = encode_color_frame(frame, qp)
    decoded = decode_color_frame(encoded)

    quality = psnr(frame, decoded)

    sparsity = np.mean([
        np.mean(channel.levels == 0)
        for channel in encoded
    ]) * 100

    ax.imshow(cv2.cvtColor(decoded, cv2.COLOR_BGR2RGB))

    ax.set_title(
        f"QP = {qp}\n"
        f"PSNR = {quality:.2f} dB\n"
        f"Zeros = {sparsity:.1f}%"
    )
    ax.axis("off")

plt.tight_layout()
plt.savefig("assets/intra_comparison.png", dpi=150)
plt.show()