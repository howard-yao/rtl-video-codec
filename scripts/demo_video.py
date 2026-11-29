import cv2
import numpy as np

from codec.video import encode_video, decode_video
from codec.bitstream import save_video, load_video

from pathlib import Path


def read_video(path, max_frames=30, width=160):
    cap = cv2.VideoCapture(path)

    if not cap.isOpened():
        raise ValueError("Failed to open video")

    fps = cap.get(cv2.CAP_PROP_FPS)
    frames = []

    while len(frames) < max_frames:
        ret, frame = cap.read()

        if not ret:
            break

        # Resize while preserving aspect ratio
        h, w = frame.shape[:2]
        height = round(h * width / w)

        frame = cv2.resize(
            frame, (width, height),
            interpolation=cv2.INTER_AREA
        )

        # Convert to grayscale
        frame = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        frames.append(frame)

    cap.release()

    return frames, fps

def write_video(path, frames, fps):
    h, w = frames[0].shape

    writer = cv2.VideoWriter(
        path,
        cv2.VideoWriter_fourcc(*"mp4v"),
        fps,
        (w, h),
        isColor=True
    )

    if not writer.isOpened():
        raise ValueError("Failed to create output video")

    for frame in frames:
        frame = cv2.cvtColor(frame, cv2.COLOR_GRAY2BGR)
        writer.write(frame)

    writer.release()

def psnr(original, reconstructed):
    error = original.astype(float) - reconstructed.astype(float)
    mse = np.mean(error ** 2)

    if mse == 0:
        return float("inf")

    return 10 * np.log10(255 ** 2 / mse)

def main():
    frames, fps = read_video(
        "assets/input.mp4",
        max_frames=150,
        width=640
    )

    qp = 24
    gop_size = 10

    print(f"Encoding {len(frames)} frames...")

    encoded = encode_video(frames, fps, qp, gop_size)

    # Save the compressed bitstream
    path = "assets/compressed.bin"
    save_video(encoded, path)

    # Decode independently from the file
    loaded = load_video(path)
    decoded = decode_video(loaded)

    for idx, (original, recon) in enumerate(zip(frames, decoded)):
        frame_type = "I" if idx % gop_size == 0 else "P"

        quality = psnr(original, recon)
        sparsity = np.mean(encoded.frames[idx].levels == 0)

        print(
            f"Frame {idx:03d} [{frame_type}] | "
            f"PSNR: {quality:.2f} dB | "
            f"Zeros: {sparsity:.1%}"
        )

    write_video("assets/original.mp4", frames, fps)
    write_video("assets/reconstructed.mp4", decoded, fps)
    raw_size = sum(frame.nbytes for frame in frames)
    compressed_size = Path(path).stat().st_size

    ratio = raw_size / compressed_size
    bpp = compressed_size * 8 / sum(frame.size for frame in frames)

    print(f"Raw size:        {raw_size:,} bytes")
    print(f"Compressed size: {compressed_size:,} bytes")
    print(f"Compression:     {ratio:.2f}x")
    print(f"Bits per pixel:  {bpp:.3f}")


if __name__ == "__main__":
    main()