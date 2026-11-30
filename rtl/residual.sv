module residual (
    input  logic [7:0] original [0:3][0:3],
    input  logic [7:0] prediction [0:3][0:3],
    output logic signed [8:0] diff [0:3][0:3]
);

    for (genvar i = 0; i < 4; i++) begin : gen_row
        for (genvar j = 0; j < 4; j++) begin : gen_col

            assign diff[i][j] =
                $signed({1'b0, original[i][j]}) -
                $signed({1'b0, prediction[i][j]});

        end
    end

endmodule
