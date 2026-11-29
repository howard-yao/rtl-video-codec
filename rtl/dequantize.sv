module dequantize #(
    parameter int IN_W  = 14,
    parameter int OUT_W = 17
)(
    input logic [5:0] qp,

    input  logic signed [IN_W-1:0]  level [0:3][0:3],
    output logic signed [OUT_W-1:0] coeff [0:3][0:3]
);

    localparam int V_W = 6;
    localparam int PROD_W = IN_W + V_W;
    localparam int SHIFT_W = PROD_W + 8;

    logic [3:0] k;
    logic [2:0] r;

    logic signed [V_W-1:0] v_ee;
    logic signed [V_W-1:0] v_mixed;
    logic signed [V_W-1:0] v_oo;

    // QP decomposition
    assign k = 4'(qp / 6'd6);
    assign r = 3'(qp % 6'd6);

    // V lookup table
    always_comb begin
        case (r)
            3'd0: begin
                v_ee    = 6'sd10;
                v_mixed = 6'sd13;
                v_oo    = 6'sd16;
            end

            3'd1: begin
                v_ee    = 6'sd11;
                v_mixed = 6'sd14;
                v_oo    = 6'sd18;
            end

            3'd2: begin
                v_ee    = 6'sd13;
                v_mixed = 6'sd16;
                v_oo    = 6'sd20;
            end

            3'd3: begin
                v_ee    = 6'sd14;
                v_mixed = 6'sd18;
                v_oo    = 6'sd23;
            end

            3'd4: begin
                v_ee    = 6'sd16;
                v_mixed = 6'sd20;
                v_oo    = 6'sd25;
            end

            3'd5: begin
                v_ee    = 6'sd18;
                v_mixed = 6'sd23;
                v_oo    = 6'sd29;
            end

            default: begin
                v_ee    = '0;
                v_mixed = '0;
                v_oo    = '0;
            end
        endcase
    end

    // Parallel coefficient dequantization
    for (genvar i = 0; i < 4; i++) begin : gen_row
        for (genvar j = 0; j < 4; j++) begin : gen_col

            localparam int POS = (i % 2) + (j % 2);

            logic signed [V_W-1:0] v;
            logic signed [PROD_W-1:0] product;
            logic signed [SHIFT_W-1:0] shifted;

            // Select scaling factor
            assign v = (POS == 0) ? v_ee :
                       (POS == 1) ? v_mixed : v_oo;

            // Multiply and scale
            assign product = level[i][j] * v;
            assign shifted = SHIFT_W'(product) <<< k;

            // Invalid QP produces zero
            assign coeff[i][j] = (qp > 6'd51) ?
                                '0 : OUT_W'(shifted);

        end
    end

endmodule