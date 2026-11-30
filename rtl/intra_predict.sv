module intra_predict (
    input logic [7:0] top  [0:3],
    input logic [7:0] left [0:3],

    input logic top_valid,
    input logic left_valid,
    input logic [1:0] mode,

    output logic mode_valid,
    output logic [7:0] prediction [0:3][0:3]
);

    localparam logic [1:0] DC         = 2'd0;
    localparam logic [1:0] VERTICAL   = 2'd1;
    localparam logic [1:0] HORIZONTAL = 2'd2;

    logic [9:0] top_sum;
    logic [9:0] left_sum;
    logic [10:0] total_sum;

    logic [7:0] dc_value;

    // Sum neighboring pixels
    assign top_sum =
        10'(top[0]) + 10'(top[1]) +
        10'(top[2]) + 10'(top[3]);

    assign left_sum =
        10'(left[0]) + 10'(left[1]) +
        10'(left[2]) + 10'(left[3]);

    assign total_sum = 11'(top_sum) + 11'(left_sum);

    // DC prediction with boundary handling
    always_comb begin
        case ({top_valid, left_valid})

            2'b11:
                dc_value = 8'((total_sum + 11'd4) >> 3);

            2'b10:
                dc_value = 8'((top_sum + 10'd2) >> 2);

            2'b01:
                dc_value = 8'((left_sum + 10'd2) >> 2);

            default:
                dc_value = 8'd128;

        endcase
    end

    // Check mode availability
    assign mode_valid =
        (mode == DC) ||
        ((mode == VERTICAL) && top_valid) ||
        ((mode == HORIZONTAL) && left_valid);

    // Generate prediction block
    for (genvar i = 0; i < 4; i++) begin : gen_row
        for (genvar j = 0; j < 4; j++) begin : gen_col

            always_comb begin
                case (mode)

                    DC:
                        prediction[i][j] = dc_value;

                    VERTICAL:
                        prediction[i][j] =
                            top_valid ? top[j] : dc_value;

                    HORIZONTAL:
                        prediction[i][j] =
                            left_valid ? left[i] : dc_value;

                    default:
                        prediction[i][j] = dc_value;

                endcase
            end

        end
    end

endmodule
