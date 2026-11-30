module inverse_transform_1d #(
    parameter int IN_W  = 17,
    parameter int OUT_W = IN_W + 2
)(
    input  logic signed [IN_W-1:0]  x [0:3],
    output logic signed [OUT_W-1:0] y [0:3]
);

    localparam int SUM_W = IN_W + 1;

    logic signed [SUM_W-1:0] s0, s1, s2, s3;

    // Butterfly stage 1
    assign s0 = SUM_W'(x[0]) + SUM_W'(x[2]);
    assign s1 = SUM_W'(x[0]) - SUM_W'(x[2]);
    assign s2 = (SUM_W'(x[1]) >>> 1) - SUM_W'(x[3]);
    assign s3 = SUM_W'(x[1]) + (SUM_W'(x[3]) >>> 1);

    // Butterfly stage 2
    assign y[0] = OUT_W'(s0) + OUT_W'(s3);
    assign y[1] = OUT_W'(s1) + OUT_W'(s2);
    assign y[2] = OUT_W'(s1) - OUT_W'(s2);
    assign y[3] = OUT_W'(s0) - OUT_W'(s3);

endmodule
