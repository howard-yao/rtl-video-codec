module reconstruct #(
    parameter int RES_W = 16
)(
    input  logic [7:0] prediction [0:3][0:3],
    input  logic signed [RES_W-1:0] residual [0:3][0:3],
    output logic [7:0] reconstructed [0:3][0:3]
);

    localparam int SUM_W = RES_W + 1;

    for (genvar i = 0; i < 4; i++) begin : gen_row
        for (genvar j = 0; j < 4; j++) begin : gen_col

            logic signed [SUM_W-1:0] sum;

            // Add prediction and reconstructed residual
            assign sum =
                SUM_W'($signed({1'b0, prediction[i][j]})) +
                SUM_W'(residual[i][j]);

            // Saturation
            assign reconstructed[i][j] =
                (sum < 0)   ? 8'd0   :
                (sum > 255) ? 8'd255 :
                sum[7:0];

        end
    end

endmodule
