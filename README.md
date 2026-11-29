# Hardware-Accelerated Video Codec

An H.264-inspired hybrid video codec with RTL accelerator design, and hardware-software co-design.

The project implements a Python reference codec and progressively maps its computational kernels to synthesizable SystemVerilog.

## Intra-Frame Encoding Results

The intra-frame codec implements 4×4 spatial prediction,
SAD-based mode selection, integer transform, quantization,
and closed-loop reconstruction.

The following experiment evaluates reconstruction quality
and coefficient sparsity across different quantization
parameters (QP).

![Intra-frame reconstruction comparison](assets/intra_comparison.png)

| QP | PSNR (dB) | Zero Coefficients |
|---:|----------:|------------------:|
| 12 | 50.35     | 18.7%             |
| 24 | 39.43     | 36.8%             |
| 36 | 28.43     | 67.5%             |
| 48 | 19.87     | 94.0%             |

Increasing QP produces sparser transform coefficients at
the cost of reconstruction quality, demonstrating the
trade-off between compressibility and distortion.

At QP 48, 94% of the quantized coefficients are zero,
providing significant potential for entropy coding.

> Coefficient sparsity represents compression potential,
> rather than the actual bitstream compression ratio.

### Reproduce the Results

```bash
source .venv/bin/activate
python -m scripts.demo_intra
```

## Video Compression Results

The codec supports end-to-end grayscale video compression
through I/P-frame encoding, SAD-based motion estimation,
integer transforms, quantization, and entropy coding.

The compressed bitstream can be independently decoded
without access to the original video.

### Compression Performance

| Metric | Result |
|---|---:|
| Raw video size | 34,560,000 bytes |
| Compressed bitstream size | 14,012,081 bytes |
| Compression ratio | 2.47× |
| Storage reduction | 59.46% |
| Original bits per pixel | 8.000 |
| Compressed bits per pixel | 3.244 |

### Video Reconstruction

[Original Video](assets/original.mp4) |
[Reconstructed Video](assets/reconstructed.mp4)

### Codec Pipeline

```text
Input Video
    ↓
Intra / Inter Prediction
    ↓
Integer Transform & Quantization
    ↓
Zigzag Scan & Run-Length Encoding
    ↓
Exp-Golomb Coding
    ↓
Compressed Binary Bitstream (.bin)
    ↓
Entropy Decoding
    ↓
Inverse Quantization & Transform
    ↓
Motion Compensation & Reconstruction
    ↓
Output Video
```

The current implementation uses a custom H.264-inspired
bitstream format rather than a standard-compliant H.264
bitstream.

### Reproduce the Results

```bash
source .venv/bin/activate
python -m scripts.demo_video
```
