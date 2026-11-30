import numpy as np

from codec.rtl_backend import RTLBackend


def main():

    original = np.full(
        (4, 4), 128, dtype=np.uint8
    )

    with RTLBackend() as backend:

        result = backend.encode_block(
            original=original,
            qp=24
        )

        print("Original:")
        print(original)

        print("\nQuantized levels:")
        print(result.levels)

        print("\nReconstructed:")
        print(result.reconstructed)

        print("\nMode:", result.mode)
        print("SAD:", result.score)
        print("Cycles:", result.cycles)

        np.testing.assert_array_equal(
            result.reconstructed, original
        )

        assert np.all(result.levels == 0)

        print("\nRTL smoke check passed.")


if __name__ == "__main__":
    main()