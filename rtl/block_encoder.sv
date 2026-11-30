module block_encoder (
    input logic clk,
    input logic reset,

    // Input handshake
    input  logic in_valid,
    output logic in_ready,

    input logic is_inter,
    input logic [5:0] qp,
    input logic [7:0] original [0:3][0:3],

    // Intra reference data
    input logic [7:0] top  [0:3],
    input logic [7:0] left [0:3],
    input logic top_valid,
    input logic left_valid,

    // Inter reference data
    input logic [7:0] window [0:11][0:11],
    input logic candidate_valid [0:8][0:8],

    // Output handshake
    output logic out_valid,
    input  logic out_ready,

    // Prediction metadata
    output logic out_is_inter,
    output logic best_found,
    output logic [1:0] best_mode,
    output logic signed [4:0] best_dy,
    output logic signed [4:0] best_dx,
    output logic [11:0] best_score,

    // Encoding results
    output logic signed [13:0] levels [0:3][0:3],
    output logic [7:0] reconstructed [0:3][0:3]
);

    typedef enum logic [1:0] {
        IDLE,
        WAIT_PRED,
        DONE
    } state_t;

    state_t state;

    // Input registers
    logic [5:0] qp_reg;
    logic [7:0] original_reg [0:3][0:3];

    // Prediction handshake
    logic pred_in_valid;
    logic pred_in_ready;
    logic pred_out_valid;
    logic pred_out_ready;

    // Prediction results
    logic pred_is_inter;
    logic pred_found;
    logic [1:0] pred_mode;
    logic signed [4:0] pred_dy;
    logic signed [4:0] pred_dx;
    logic [11:0] pred_score;
    logic [7:0] prediction [0:3][0:3];

    // Combinational codec outputs
    logic signed [13:0] core_levels [0:3][0:3];
    logic [7:0] core_reconstructed [0:3][0:3];

    // External handshake
    assign in_ready =
        (state == IDLE) && pred_in_ready;

    assign out_valid = (state == DONE);

    // Prediction handshake
    assign pred_in_valid =
        (state == IDLE) && in_valid;

    assign pred_out_ready = (state == WAIT_PRED);

    // Prediction engine
    prediction_engine prediction_inst (
        .clk(clk),
        .reset(reset),

        .in_valid(pred_in_valid),
        .in_ready(pred_in_ready),

        .is_inter(is_inter),
        .original(original),

        .top(top),
        .left(left),
        .top_valid(top_valid),
        .left_valid(left_valid),

        .window(window),
        .candidate_valid(candidate_valid),

        .out_valid(pred_out_valid),
        .out_ready(pred_out_ready),

        .out_is_inter(pred_is_inter),
        .best_found(pred_found),
        .best_mode(pred_mode),
        .best_dy(pred_dy),
        .best_dx(pred_dx),
        .best_score(pred_score),
        .best_prediction(prediction)
    );

    // Codec datapath
    codec_core codec_inst (
        .qp(qp_reg),
        .original(original_reg),
        .prediction(prediction),

        .levels(core_levels),
        .reconstructed(core_reconstructed)
    );

    // Block controller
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

                        original_reg <= original;
                        qp_reg       <= qp;

                        best_found <= 1'b0;

                        state <= WAIT_PRED;

                    end
                end

                WAIT_PRED: begin
                    if (pred_out_valid && pred_out_ready) begin

                        // Capture prediction metadata
                        out_is_inter <= pred_is_inter;
                        best_found   <= pred_found;
                        best_mode    <= pred_mode;
                        best_dy      <= pred_dy;
                        best_dx      <= pred_dx;
                        best_score   <= pred_score;

                        // Capture encoding results
                        if (pred_found) begin

                            levels <= core_levels;
                            reconstructed <= core_reconstructed;

                        end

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
