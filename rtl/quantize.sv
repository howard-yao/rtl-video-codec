module quantize #(
    parameter int IN_W  = 15,
    parameter int OUT_W = IN_W - 1
)(
    input  logic [5:0] qp,

    input  logic signed [IN_W-1:0]  coeff [0:3][0:3],
    output logic signed [OUT_W-1:0] level [0:3][0:3]
);

    localparam int MF_W   = 14;
    localparam int PROD_W = IN_W + MF_W;
    localparam int ACC_W  = PROD_W + 1;

    logic [3:0] k;
    logic [2:0] r;
    logic [4:0] qbits;

    logic [MF_W-1:0] mf_ee;
    logic [MF_W-1:0] mf_mixed;
    logic [MF_W-1:0] mf_oo;

    logic [ACC_W-1:0] offset;

    // QP decomposition
    assign k = 4'(qp / 6'd6);
    assign r = 3'(qp % 6'd6);

    assign qbits = 5'd15 + 5'(k);

    // Shared rounding offset
    assign offset = ACC_W'(1) << (qbits - 5'd1);

    // MF lookup table
    always_comb begin
        case (r)
            3'd0: begin
                mf_ee    = 14'd13107;
                mf_mixed = 14'd8066;
                mf_oo    = 14'd5243;
            end

            3'd1: begin
                mf_ee    = 14'd11916;
                mf_mixed = 14'd7490;
                mf_oo    = 14'd4660;
            end

            3'd2: begin
                mf_ee    = 14'd10082;
                mf_mixed = 14'd6554;
                mf_oo    = 14'd4194;
            end

            3'd3: begin
                mf_ee    = 14'd9362;
                mf_mixed = 14'd5825;
                mf_oo    = 14'd3647;
            end

            3'd4: begin
                mf_ee    = 14'd8192;
                mf_mixed = 14'd5243;
                mf_oo    = 14'd3355;
            end

            3'd5: begin
                mf_ee    = 14'd7282;
                mf_mixed = 14'd4559;
                mf_oo    = 14'd2893;
            end

            default: begin
                mf_ee    = '0;
                mf_mixed = '0;
                mf_oo    = '0;
            end
        endcase
    end

    // Parallel coefficient quantization
    for (genvar i = 0; i < 4; i++) begin : gen_row
        for (genvar j = 0; j < 4; j++) begin : gen_col

            localparam int POS = (i % 2) + (j % 2);

            logic sign_bit;
            logic [IN_W-1:0] magnitude;
            logic [MF_W-1:0] mf;
            logic [PROD_W-1:0] product;
            logic [ACC_W-1:0] rounded;
            logic [OUT_W-1:0] scaled;

            // Select MF based on coefficient position
            assign mf = (POS == 0) ? mf_ee :
                        (POS == 1) ? mf_mixed : mf_oo;

            // Absolute value
            assign sign_bit = coeff[i][j][IN_W-1];

            assign magnitude = sign_bit ?
                -$unsigned(coeff[i][j]) :
                 $unsigned(coeff[i][j]);

            // Multiply and round
            assign product = magnitude * mf;
            assign rounded = ACC_W'(product) + offset;

            // Quantization scaling
            assign scaled = OUT_W'(rounded >> qbits);

            // Restore sign; invalid QP produces zero
            assign level[i][j] = (qp > 6'd51) ? '0 :
                sign_bit ? -$signed(scaled) : $signed(scaled);

        end
    end

endmodule
