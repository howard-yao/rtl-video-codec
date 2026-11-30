module prediction_engine (
    input logic clk,
    input logic reset,

    // Input handshake
    input  logic in_valid,
    output logic in_ready,

    input logic is_inter,
    input logic [7:0] original [0:3][0:3],

    // Intra prediction inputs
    input logic [7:0] top  [0:3],
    input logic [7:0] left [0:3],
    input logic top_valid,
    input logic left_valid,

    // Inter prediction inputs
    input logic [7:0] window [0:11][0:11],
    input logic candidate_valid [0:8][0:8],

    // Output handshake
    output logic out_valid,
    input  logic out_ready,

    // Prediction results
    output logic out_is_inter,
    output logic best_found,
    output logic [1:0] best_mode,
    output logic signed [4:0] best_dy,
    output logic signed [4:0] best_dx,
    output logic [11:0] best_score,
    output logic [7:0] best_prediction [0:3][0:3]
);
    // Block level prediction engine

    typedef enum logic [1:0] {
        IDLE,
        WAIT_INTER,
        DONE
    } state_t;

    state_t state;

    // Intra prediction results
    logic [1:0] intra_mode;
    logic [11:0] intra_score;
    logic [7:0] intra_prediction [0:3][0:3];

    // Inter prediction handshake
    logic me_in_valid;
    logic me_in_ready;
    logic me_out_valid;
    logic me_out_ready;

    // Inter prediction results
    logic me_found;
    logic signed [4:0] me_dy;
    logic signed [4:0] me_dx;
    logic [11:0] me_score;
    logic [7:0] me_prediction [0:3][0:3];

    // External handshake
    assign in_ready =
        (state == IDLE) &&
        (!is_inter || me_in_ready);

    assign out_valid = (state == DONE);

    // Motion estimator handshake
    assign me_in_valid =
        (state == IDLE) && in_valid && is_inter;

    assign me_out_ready = (state == WAIT_INTER);

    // Intra prediction engine
    intra_mode_select intra_inst (
        .original(original),

        .top(top),
        .left(left),
        .top_valid(top_valid),
        .left_valid(left_valid),

        .best_mode(intra_mode),
        .best_score(intra_score),
        .best_prediction(intra_prediction)
    );

    // Inter prediction engine
    motion_estimator inter_inst (
        .clk(clk),
        .reset(reset),

        .in_valid(me_in_valid),
        .in_ready(me_in_ready),

        .original(original),
        .window(window),
        .candidate_valid(candidate_valid),

        .out_valid(me_out_valid),
        .out_ready(me_out_ready),

        .best_found(me_found),
        .best_dy(me_dy),
        .best_dx(me_dx),
        .best_score(me_score),
        .best_prediction(me_prediction)
    );

    // Prediction controller
    always_ff @(posedge clk) begin

        if (reset) begin

            state        <= IDLE;
            out_is_inter <= 1'b0;
            best_found   <= 1'b0;
            best_mode    <= '0;
            best_dy      <= '0;
            best_dx      <= '0;
            best_score   <= '0;

        end else begin

            case (state)

                IDLE: begin
                    if (in_valid && in_ready) begin

                        out_is_inter <= is_inter;
                        best_found <= 1'b0;

                        if (is_inter) begin

                            state <= WAIT_INTER;

                        end else begin

                            best_mode       <= intra_mode;
                            best_score      <= intra_score;
                            best_prediction <= intra_prediction;

                            best_dy    <= '0;
                            best_dx    <= '0;
                            best_found <= 1'b1;

                            state <= DONE;

                        end
                    end
                end

                WAIT_INTER: begin
                    if (me_out_valid && me_out_ready) begin

                        best_mode       <= '0;
                        best_dy         <= me_dy;
                        best_dx         <= me_dx;
                        best_score      <= me_score;
                        best_prediction <= me_prediction;
                        best_found      <= me_found;

                        state <= DONE;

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
