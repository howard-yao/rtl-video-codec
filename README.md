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
