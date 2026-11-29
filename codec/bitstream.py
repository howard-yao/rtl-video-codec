import struct
import numpy as np
from pathlib import Path

from codec.intra import IntraFrame
from codec.inter import InterFrame
from codec.video import EncodedVideo

from codec.entropy import (
    write_se,
    read_se,
    write_block,
    read_block,
)

B = 4
MAGIC = b"MVC1"
# > : Big Endian
# 4s : 4 byte string
# I : 32 bit integer
# d : 64 bit floating point
HEADER = struct.Struct(">4sIIdII")

class BitWriter:
    def __init__(self):
        self.data = bytearray()
        self.buffer = 0
        self.count = 0

    def write_bit(self, bit):
        # Append one bit to the buffer
        self.buffer = (self.buffer << 1) | (bit & 1)
        self.count += 1

        # Flush a complete byte
        if self.count == 8:
            self.data.append(self.buffer)
            self.buffer = 0
            self.count = 0

    def write_bits(self, value, n):
        # Write bits from MSB to LSB
        for i in range(n - 1, -1, -1):
            self.write_bit((value >> i) & 1)

    def finish(self):
        # Zero-pad the final incomplete byte
        if self.count > 0:
            self.data.append(
                self.buffer << (8 - self.count)
            )
            self.buffer = 0
            self.count = 0

        return bytes(self.data)

class BitReader:
    def __init__(self, data):
        self.data = data
        self.position = 0

    def read_bit(self):
        if self.position >= len(self.data) * 8:
            raise EOFError("End of bitstream")

        byte_index = self.position // 8
        bit_index = 7 - self.position % 8

        bit = (self.data[byte_index] >> bit_index) & 1

        self.position += 1

        return bit

    def read_bits(self, n):
        value = 0

        for _ in range(n):
            value = (value << 1) | self.read_bit()

        return value

def serialize_video(video):
    """Convert an EncodedVideo into a binary bitstream."""

    h, w = video.shape
    bh = (h + B - 1) // B
    bw = (w + B - 1) // B

    header = HEADER.pack(
        MAGIC,
        h,
        w,
        video.fps,
        len(video.frames),
        video.gop_size
    )

    writer = BitWriter()

    for frame in video.frames:

        if isinstance(frame, IntraFrame):
            frame_type = 0
        elif isinstance(frame, InterFrame):
            frame_type = 1
        else:
            raise ValueError("Invalid frame type")

        # Frame header
        writer.write_bit(frame_type)
        writer.write_bits(frame.qp, 6)

        for by in range(bh):
            for bx in range(bw):

                # Encode prediction metadata
                if frame_type == 0:
                    mode = int(frame.modes[by, bx])
                    writer.write_bits(mode, 2)

                else:
                    dy, dx = frame.motion_vectors[by, bx]

                    write_se(writer, dy)
                    write_se(writer, dx)

                # Encode quantized residual coefficients
                write_block(writer, frame.levels[by, bx])

    return header + writer.finish()

def deserialize_video(data):
    """Restore an EncodedVideo from a binary bitstream."""

    if len(data) < HEADER.size:
        raise ValueError("Invalid video header")

    magic, h, w, fps, frame_count, gop_size = \
        HEADER.unpack_from(data)

    if magic != MAGIC:
        raise ValueError("Invalid file format")

    if min(h, w, frame_count, gop_size) <= 0:
        raise ValueError("Invalid video metadata")

    if not np.isfinite(fps) or fps <= 0:
        raise ValueError("Invalid frame rate")

    bh = (h + B - 1) // B
    bw = (w + B - 1) // B

    reader = BitReader(data[HEADER.size:])
    frames = []

    for idx in range(frame_count):

        frame_type = reader.read_bit()
        qp = reader.read_bits(6)

        if qp > 51:
            raise ValueError("Invalid QP")

        if idx == 0 and frame_type != 0:
            raise ValueError("Missing initial I-frame")

        levels = np.zeros(
            (bh, bw, B, B), dtype=np.int32
        )

        if frame_type == 0:

            modes = np.zeros(
                (bh, bw), dtype=np.uint8
            )

            for by in range(bh):
                for bx in range(bw):

                    mode = reader.read_bits(2)

                    if mode > 2:
                        raise ValueError("Invalid intra mode")

                    modes[by, bx] = mode
                    levels[by, bx] = read_block(reader)

            frame = IntraFrame(
                shape=(h, w),
                qp=qp,
                modes=modes,
                levels=levels
            )

        else:

            motion_vectors = np.zeros(
                (bh, bw, 2), dtype=np.int16
            )

            for by in range(bh):
                for bx in range(bw):

                    dy = read_se(reader)
                    dx = read_se(reader)

                    motion_vectors[by, bx] = (dy, dx)
                    levels[by, bx] = read_block(reader)

            frame = InterFrame(
                shape=(h, w),
                qp=qp,
                motion_vectors=motion_vectors,
                levels=levels
            )

        frames.append(frame)

    return EncodedVideo(
        shape=(h, w),
        fps=fps,
        gop_size=gop_size,
        frames=frames
    )

def save_video(video, path):
    data = serialize_video(video)
    Path(path).write_bytes(data)


def load_video(path):
    data = Path(path).read_bytes()
    return deserialize_video(data)