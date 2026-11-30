module inverse_transform_2d #(
    parameter int IN_W  = 17,
    parameter int MID_W = IN_W + 2,
    parameter int RAW_W = MID_W + 2,
    parameter int OUT_W = RAW_W - 5
)(
    input  logic signed [IN_W-1:0]  x [0:3][0:3],
    output logic signed [OUT_W-1:0] y [0:3][0:3]
);

    localparam int ROUND_W = RAW_W + 1;

    logic signed [MID_W-1:0] row_out [0:3][0:3];
    logic signed [MID_W-1:0] col_in  [0:3][0:3];
    logic signed [RAW_W-1:0] col_out [0:3][0:3];

    // Row transforms
    for (genvar i = 0; i < 4; i++) begin : gen_row

        inverse_transform_1d #(
            .IN_W(IN_W),
            .OUT_W(MID_W)
        ) row_transform (
            .x(x[i]),
            .y(row_out[i])
        );

    end

    // Transpose
    for (genvar i = 0; i < 4; i++) begin : gen_transpose_row
        for (genvar j = 0; j < 4; j++) begin : gen_transpose_col
            assign col_in[i][j] = row_out[j][i];
        end
    end

    // Column transforms
    for (genvar i = 0; i < 4; i++) begin : gen_col

        inverse_transform_1d #(
            .IN_W(MID_W),
            .OUT_W(RAW_W)
        ) col_transform (
            .x(col_in[i]),
            .y(col_out[i])
        );

    end

    // Restore orientation and normalize
    for (genvar r = 0; r < 4; r++) begin : gen_output_row
        for (genvar c = 0; c < 4; c++) begin : gen_output_col

            logic signed [ROUND_W-1:0] rounded;
            // + 32 as rounding offset
            assign rounded = ROUND_W'(col_out[c][r]) + ROUND_W'(32);
            assign y[r][c] = OUT_W'(rounded >>> 6);

        end
    end

endmodule
