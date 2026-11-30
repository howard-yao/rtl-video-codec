from dataclasses import dataclass

from codec.intra import (
    IntraFrame,
    encode_intra_frame,
    decode_intra_frame,
)

from codec.inter import (
    InterFrame,
    encode_inter_frame,
    decode_inter_frame,
)


@dataclass
class EncodedVideo:
    shape: tuple
    fps: float
    gop_size: int
    frames: list

"frames takes a list of images"
def encode_video(frames, fps, qp, gop_size=10, backend=None):
    if len(frames) == 0:
        raise ValueError("Empty video")

    if gop_size <= 0:
        raise ValueError("Invalid GOP size")

    encoded_frames = []
    reference = None

    for idx, frame in enumerate(frames):

        if idx % gop_size == 0:
            # I-frame encoding
            encoded, recon = encode_intra_frame(
                frame,
                qp,
                backend=backend
            )

        else:
            # P-frame encoding
            encoded, recon = encode_inter_frame(
                frame,
                reference,
                qp,
                backend=backend
            )

        # Store encoded frame
        encoded_frames.append(encoded)

        # Update reference for the next frame
        reference = recon

    return EncodedVideo(
        shape=frames[0].shape,
        fps=fps,
        gop_size=gop_size,
        frames=encoded_frames
    )

def decode_video(video):
    decoded_frames = []
    reference = None

    for encoded in video.frames:

        if isinstance(encoded, IntraFrame):
            recon = decode_intra_frame(encoded)

        elif isinstance(encoded, InterFrame):
            if reference is None:
                raise ValueError("Missing reference frame")

            recon = decode_inter_frame(encoded, reference)

        else:
            raise ValueError("Invalid frame type")

        decoded_frames.append(recon)

        reference = recon

    return decoded_frames