module intra_mode_select (
    input logic [7:0] original [0:3][0:3],

    input logic [7:0] top  [0:3],
    input logic [7:0] left [0:3],

    input logic top_valid,
    input logic left_valid,

    output logic [1:0] best_mode,
    output logic [11:0] best_score,
    output logic [7:0] best_prediction [0:3][0:3]
);

    localparam logic [1:0] DC         = 2'd0;
    localparam logic [1:0] VERTICAL   = 2'd1;
    localparam logic [1:0] HORIZONTAL = 2'd2;

    logic [7:0] predictions [0:2][0:3][0:3];
    logic [11:0] scores [0:2];
    logic mode_valid [0:2];

    // Generate and evaluate all prediction modes
    for (genvar m = 0; m < 3; m++) begin : gen_mode

        intra_predict predict_inst (
            .top(top),
            .left(left),
            .top_valid(top_valid),
            .left_valid(left_valid),
            .mode(2'(m)),
            .mode_valid(mode_valid[m]),
            .prediction(predictions[m])
        );

        sad sad_inst (
            .original(original),
            .candidate(predictions[m]),
            .score(scores[m])
        );

    end

    // Select minimum SAD; preserve tie-breaking order
    always_comb begin

        best_mode  = DC;
        best_score = scores[DC];

        if (mode_valid[VERTICAL] &&
            scores[VERTICAL] < best_score) begin

            best_mode  = VERTICAL;
            best_score = scores[VERTICAL];

        end

        if (mode_valid[HORIZONTAL] &&
            scores[HORIZONTAL] < best_score) begin

            best_mode  = HORIZONTAL;
            best_score = scores[HORIZONTAL];

        end
    end

    // Select the winning prediction block
    assign best_prediction = predictions[best_mode];

endmodule
