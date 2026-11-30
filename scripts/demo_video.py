import cv2
import numpy as np
import argparse
import time
from pathlib import Path

from codec.video import encode_video, decode_video
from codec.rtl_backend import RTLBackend
from codec.bitstream import (
    save_video,
    load_video,
    serialize_video,
)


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

def verify_bit_exact(golden, rtl):

    assert len(golden.frames) == len(rtl.frames)

    for idx, (expected, actual) in enumerate(
        zip(golden.frames, rtl.frames)
    ):

        assert type(expected) is type(actual), (
            f"Frame {idx}: frame type mismatch"
        )

        # Compare prediction metadata
        if hasattr(expected, "modes"):

            np.testing.assert_array_equal(
                expected.modes,
                actual.modes,
                err_msg=f"Frame {idx}: intra mode mismatch"
            )

        else:

            np.testing.assert_array_equal(
                expected.motion_vectors,
                actual.motion_vectors,
                err_msg=f"Frame {idx}: motion vector mismatch"
            )

        # Compare quantized coefficients
        np.testing.assert_array_equal(
            expected.levels,
            actual.levels,
            err_msg=f"Frame {idx}: coefficient mismatch"
        )

    # Compare serialized bitstreams
    assert serialize_video(golden) == serialize_video(rtl), (
        "Serialized bitstream mismatch"
    )

    # Compare decoded pixels
    np.testing.assert_array_equal(
        decode_video(golden),
        decode_video(rtl),
        err_msg="Decoded video mismatch"
    )

def main():

    # Command-line configuration
    parser = argparse.ArgumentParser()

    parser.add_argument("--input", default="assets/input.mp4")
    parser.add_argument("--backend", choices=["python", "rtl"],
                        default="python")
    parser.add_argument("--qp", type=int, default=24)
    parser.add_argument("--width", type=int, default=160)
    parser.add_argument("--frames", type=int, default=30)
    parser.add_argument("--gop", type=int, default=10)
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--clock-mhz", type=float, default=100)

    args = parser.parse_args()

    # Load original video
    frames, fps = read_video(
        args.input,
        max_frames=args.frames,
        width=args.width
    )

    if len(frames) == 0:
        raise ValueError("Empty video")

    h, w = frames[0].shape

    print(f"Backend:    {args.backend}")
    print(f"Resolution: {w}x{h}")
    print(f"Frames:     {len(frames)}")
    print(f"QP:         {args.qp}")
    print(f"GOP size:   {args.gop}")

    total_cycles = 0
    total_blocks = 0

    # Encode video
    start = time.perf_counter()

    if args.backend == "rtl":

        with RTLBackend() as backend:

            encoded = encode_video(
                frames,
                fps,
                qp=args.qp,
                gop_size=args.gop,
                backend=backend
            )

            total_cycles = backend.total_cycles
            total_blocks = backend.total_blocks

    else:

        encoded = encode_video(
            frames,
            fps,
            qp=args.qp,
            gop_size=args.gop
        )

    encode_time = time.perf_counter() - start

    # Serialize compressed video
    output_dir = Path("assets")
    output_dir.mkdir(exist_ok=True)

    compressed_path = (
        output_dir / f"compressed_{args.backend}.bin"
    )

    save_video(encoded, compressed_path)

    # Decode serialized bitstream
    loaded = load_video(compressed_path)
    decoded = decode_video(loaded)

    # Export original and reconstructed videos
    write_video(
        "assets/original.mp4",
        frames,
        fps
    )

    write_video(
        f"assets/reconstructed_{args.backend}.mp4",
        decoded,
        fps
    )

    # Compression statistics
    raw_bytes = sum(frame.nbytes for frame in frames)
    compressed_bytes = compressed_path.stat().st_size

    compression_ratio = raw_bytes / compressed_bytes
    total_pixels = len(frames) * h * w

    bpp = compressed_bytes * 8 / total_pixels

    average_psnr = np.mean([
        psnr(original, reconstructed)
        for original, reconstructed in zip(frames, decoded)
    ])

    total_coefficients = sum(
        frame.levels.size
        for frame in encoded.frames
    )

    zero_coefficients = sum(
        np.count_nonzero(frame.levels == 0)
        for frame in encoded.frames
    )

    sparsity = zero_coefficients / total_coefficients

    print("\n--- Compression Results ---")

    print(f"Raw size:           {raw_bytes:,} bytes")
    print(f"Compressed size:    {compressed_bytes:,} bytes")
    print(f"Compression ratio:  {compression_ratio:.2f}x")
    print(f"Bits per pixel:     {bpp:.3f}")
    print(f"Average PSNR:       {average_psnr:.2f} dB")
    print(f"Coefficient sparsity: {sparsity:.2%}")

    # Runtime statistics
    print("\n--- Runtime Statistics ---")

    print(f"Encoding time: {encode_time:.3f} s")
    print(f"Encoding FPS:  {len(frames) / encode_time:.2f}")

    # RTL performance statistics
    if args.backend == "rtl":

        clock_freq = args.clock_mhz * 1e6

        estimated_time = total_cycles / clock_freq
        estimated_fps = len(frames) / estimated_time

        print("\n--- RTL Statistics ---")

        print(f"Total blocks:      {total_blocks:,}")
        print(f"Total cycles:      {total_cycles:,}")
        print(f"Cycles/block:      {total_cycles / total_blocks:.2f}")
        print(f"Assumed frequency: {args.clock_mhz:.0f} MHz")
        print(f"Ideal HW time:     {estimated_time:.6f} s")
        print(f"Ideal HW FPS:      {estimated_fps:.2f}")

    # Bit-exact verification
    if args.backend == "rtl" and args.verify:

        print("\n--- Bit-Exact Verification ---")
        print("Running Python golden model...")

        golden = encode_video(
            frames,
            fps,
            qp=args.qp,
            gop_size=args.gop
        )

        verify_bit_exact(golden, encoded)

        print("Bit-exact verification PASSED")


if __name__ == "__main__":
    main()