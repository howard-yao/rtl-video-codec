module motion_estimator (
    input logic clk,
    input logic reset,

    // Input interface
    input  logic in_valid,
    output logic in_ready,

    // Window = B + 2R
    input logic [7:0] original [0:3][0:3],
    input logic [7:0] window   [0:11][0:11],

    // Valid mask = 2R + 1
    input logic candidate_valid [0:8][0:8],

    // Output interface
    output logic out_valid,
    input  logic out_ready,

    output logic best_found,
    output logic signed [4:0] best_dy,
    output logic signed [4:0] best_dx,
    output logic [11:0] best_score,
    output logic [7:0] best_prediction [0:3][0:3]
);

    typedef enum logic [1:0] {
        IDLE,
        SEARCH,
        DONE
    } state_t;

    state_t state;

    // Local storage
    logic [7:0] original_reg [0:3][0:3];
    logic [7:0] window_reg [0:11][0:11];
    logic valid_reg [0:8][0:8];

    // Search position
    logic [3:0] y_idx;
    logic [3:0] x_idx;

    logic [7:0] candidate [0:3][0:3];
    logic [11:0] score;

    assign in_ready  = (state == IDLE);
    assign out_valid = (state == DONE);

    // Select candidate block
    for (genvar i = 0; i < 4; i++) begin : gen_row
        for (genvar j = 0; j < 4; j++) begin : gen_col

            assign candidate[i][j] =
                window_reg[int'(y_idx) + i]
                          [int'(x_idx) + j];

        end
    end

    // Shared SAD engine
    sad sad_inst (
        .original(original_reg),
        .candidate(candidate),
        .score(score)
    );

    always_ff @(posedge clk) begin
        if (reset) begin

            state      <= IDLE;
            y_idx      <= '0;
            x_idx      <= '0;

            best_score <= 12'hFFF;
            best_dy    <= '0;
            best_dx    <= '0;
            best_found <= 1'b0;

        end else begin

            case (state)

                IDLE: begin
                    if (in_valid && in_ready) begin

                        // Capture input data
                        original_reg <= original;
                        window_reg   <= window;
                        valid_reg    <= candidate_valid;

                        y_idx <= '0;
                        x_idx <= '0;

                        best_score <= 12'hFFF;
                        best_found <= 1'b0;

                        state <= SEARCH;

                    end
                end

                SEARCH: begin

                    // Update minimum SAD
                    if (valid_reg[y_idx][x_idx] &&
                        score <= best_score) begin

                        best_score <= score;
                        best_found <= 1'b1;

                        best_dy <= $signed({1'b0, y_idx}) - 5'sd4;

                        best_dx <= $signed({1'b0, x_idx}) - 5'sd4;

                        best_prediction <= candidate;

                    end

                    // Advance search position
                    if (x_idx == 4'd8) begin

                        x_idx <= '0;

                        if (y_idx == 4'd8) begin
                            state <= DONE;
                        end else begin
                            y_idx <= y_idx + 4'd1;
                        end

                    end else begin
                        x_idx <= x_idx + 4'd1;
                    end

                end

                DONE: begin
                    if (out_valid && out_ready) begin
                        state <= IDLE;
                    end
                end

                default: state <= IDLE;

            endcase
        end
    end

endmodule
