module forward_transform_1d #(
    parameter int IN_W  = 9,
    parameter int OUT_W = IN_W + 3
)(
    input  logic signed [IN_W-1:0]  x [0:3],
    output logic signed [OUT_W-1:0] y [0:3]
);

    logic signed [IN_W:0] s0, s1, s2, s3;

    // Butterfly stage 1
    assign s0 = x[0] + x[3];
    assign s1 = x[1] + x[2];
    assign s2 = x[1] - x[2];
    assign s3 = x[0] - x[3];

    // Butterfly stage 2
    assign y[0] = s0 + s1;
    assign y[1] = s2 + (s3 <<< 1);
    assign y[2] = s0 - s1;
    assign y[3] = s3 - (s2 <<< 1);

endmodule