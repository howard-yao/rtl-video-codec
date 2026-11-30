module codec_core (
    input logic [5:0] qp,

    input logic [7:0] original   [0:3][0:3],
    input logic [7:0] prediction [0:3][0:3],

    output logic signed [13:0] levels [0:3][0:3],
    output logic [7:0] reconstructed [0:3][0:3]
);

    logic signed [8:0]  diff        [0:3][0:3];
    logic signed [14:0] coeff       [0:3][0:3];
    logic signed [16:0] dequantized [0:3][0:3];
    logic signed [15:0] recon_diff  [0:3][0:3];

    // Residual computation
    residual residual_inst (
        .original(original),
        .prediction(prediction),
        .diff(diff)
    );

    // Forward transform
    forward_transform_2d forward_inst (
        .x(diff),
        .y(coeff)
    );

    // Quantization
    quantize quantize_inst (
        .qp(qp),
        .coeff(coeff),
        .level(levels)
    );

    // Dequantization
    dequantize dequantize_inst (
        .qp(qp),
        .level(levels),
        .coeff(dequantized)
    );

    // Inverse transform
    inverse_transform_2d inverse_inst (
        .x(dequantized),
        .y(recon_diff)
    );

    // Pixel reconstruction
    reconstruct reconstruct_inst (
        .prediction(prediction),
        .residual(recon_diff),
        .reconstructed(reconstructed)
    );

endmodule
