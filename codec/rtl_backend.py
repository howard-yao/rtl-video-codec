import ctypes as ct
import numpy as np

from pathlib import Path
from dataclasses import dataclass


@dataclass
class BlockResult:
    levels: np.ndarray
    reconstructed: np.ndarray

    mode: int
    dy: int
    dx: int
    score: int

    cycles: int

# C interface
U8_PTR = np.ctypeslib.ndpointer(
    dtype=np.uint8,
    flags=("C_CONTIGUOUS", "ALIGNED")
)

I16_PTR = np.ctypeslib.ndpointer(
    dtype=np.int16,
    flags=("C_CONTIGUOUS", "ALIGNED")
)

I32_PTR = np.ctypeslib.ndpointer(
    dtype=np.int32,
    flags=("C_CONTIGUOUS", "ALIGNED")
)

class RTLBackend:

    def __init__(self, library_path=None):

        if library_path is None:
            library_path = (
                Path(__file__).resolve().parents[1]
                / "build/verilator/libcodec.so"
            )

        self.lib = ct.CDLL(str(library_path))

        self._configure_interface()

        self.handle = self.lib.codec_create()

        if not self.handle:
            raise RuntimeError("Failed to create RTL model")

        self.total_cycles = 0
        self.total_blocks = 0

    # Configure return type mapping for the C++ interface
    def _configure_interface(self):

        # Create RTL context
        self.lib.codec_create.argtypes = []
        self.lib.codec_create.restype = ct.c_void_p

        # Destroy RTL context
        self.lib.codec_destroy.argtypes = [
            ct.c_void_p
        ]
        self.lib.codec_destroy.restype = None

        # Block encoding interface
        self.lib.codec_encode_block.argtypes = [
            ct.c_void_p,    # handle

            ct.c_uint8,     # is_inter
            ct.c_uint8,     # qp

            U8_PTR,         # original

            U8_PTR,         # top
            U8_PTR,         # left
            ct.c_uint8,     # top_valid
            ct.c_uint8,     # left_valid

            U8_PTR,         # window
            U8_PTR,         # candidate_valid

            I16_PTR,        # levels
            U8_PTR,         # reconstructed
            I32_PTR         # metadata
        ]

        self.lib.codec_encode_block.restype = ct.c_int

    # Handles array check for the RTL
    @staticmethod
    def _prepare_array(array, shape):

        if array is None:
            return np.zeros(shape, dtype=np.uint8)

        array = np.ascontiguousarray(
            array, dtype=np.uint8
        )

        if array.shape != shape:
            raise ValueError(
                f"Expected shape {shape}, got {array.shape}"
            )

        return array


    def encode_block(
        self,
        original,
        qp,
        *,
        is_inter=False,
        top=None,
        left=None,
        window=None,
        candidate_valid=None
    ):

        if self.handle is None:
            raise RuntimeError("RTL backend is closed")

        if not isinstance(qp, (int, np.integer)) or not 0 <= qp <= 51:
            raise ValueError("Invalid QP")

        if original is None:
            raise ValueError("Missing original block")

        if is_inter and (
            window is None or candidate_valid is None
        ):
            raise ValueError("Missing inter prediction inputs")

        # Neighbor availability
        top_valid = top is not None
        left_valid = left is not None

        # Prepare input buffers
        original = self._prepare_array(original, (4, 4))

        top = self._prepare_array(top, (4,))
        left = self._prepare_array(left, (4,))

        window = self._prepare_array(window, (12, 12))

        candidate_valid = self._prepare_array(
            candidate_valid, (9, 9)
        )

        # Allocate output buffers
        levels = np.zeros((4, 4), dtype=np.int16)

        reconstructed = np.zeros(
            (4, 4), dtype=np.uint8
        )

        metadata = np.zeros(5, dtype=np.int32)

        # Execute RTL transaction
        cycles = self.lib.codec_encode_block(
            self.handle,

            int(is_inter),
            int(qp),

            original,

            top,
            left,
            int(top_valid),
            int(left_valid),

            window,
            candidate_valid,

            levels,
            reconstructed,
            metadata
        )

        if cycles == -1:
            raise RuntimeError("Invalid RTL input")

        if cycles == -2:
            raise RuntimeError("RTL simulation timeout")

        if cycles <= 0:
            raise RuntimeError("RTL encoding failed")

        if metadata[0] == 0:
            raise RuntimeError("No valid prediction found")

        # Collect performance statistics
        self.total_cycles += cycles
        self.total_blocks += 1

        return BlockResult(
            levels=levels.astype(np.int32),
            reconstructed=reconstructed,

            mode=int(metadata[1]),
            dy=int(metadata[2]),
            dx=int(metadata[3]),
            score=int(metadata[4]),

            cycles=cycles
        )

    def close(self):
        if self.handle is not None:
            self.lib.codec_destroy(self.handle)
            self.handle = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()

    @property
    def average_cycles(self):

        if self.total_blocks == 0:
            return 0.0

        return self.total_cycles / self.total_blocks
    
# with RTLBackend() as backend:

#     result = backend.encode_block(
#         original=block,
#         qp=24
#     )