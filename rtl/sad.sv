module sad (
    input logic [7:0] original  [0:3][0:3],
    input logic [7:0] candidate [0:3][0:3],

    output logic [11:0] score
);
    // Adder tree for to calculate L1 of the matrix

    logic [7:0] abs_diff [0:3][0:3];

    logic [8:0]  pair_sum [0:3][0:1];
    logic [9:0]  row_sum  [0:3];
    logic [10:0] half_sum [0:1];

    // Parallel absolute differences
    for (genvar i = 0; i < 4; i++) begin : gen_row
        for (genvar j = 0; j < 4; j++) begin : gen_col

            assign abs_diff[i][j] =
                (original[i][j] >= candidate[i][j]) ?
                original[i][j] - candidate[i][j] :
                candidate[i][j] - original[i][j];

        end
    end

    // Adder tree: levels 1 and 2
    for (genvar i = 0; i < 4; i++) begin : gen_reduce

        assign pair_sum[i][0] =
            9'(abs_diff[i][0]) + 9'(abs_diff[i][1]);

        assign pair_sum[i][1] =
            9'(abs_diff[i][2]) + 9'(abs_diff[i][3]);

        assign row_sum[i] =
            10'(pair_sum[i][0]) + 10'(pair_sum[i][1]);

    end

    // Adder tree: level 3
    assign half_sum[0] =
        11'(row_sum[0]) + 11'(row_sum[1]);

    assign half_sum[1] =
        11'(row_sum[2]) + 11'(row_sum[3]);

    // Adder tree: level 4
    assign score =
        12'(half_sum[0]) + 12'(half_sum[1]);

endmodule
