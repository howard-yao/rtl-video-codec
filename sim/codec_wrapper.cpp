#include <cstdint>
#include <memory>

#include "Vblock_encoder.h"
#include "verilated.h"

// Harenss for python downstream to access RTL instance like usual functions
struct CodecContext {
    std::unique_ptr<VerilatedContext> context;
    std::unique_ptr<Vblock_encoder> dut;

    CodecContext() {
        // Constructor: init a unique smart pointer to the context

        // Context is the simulation environment, dut is the instance of the RTL running in the environment
        context = std::make_unique<VerilatedContext>();
        context->threads(1);

        dut = std::make_unique<Vblock_encoder>(
            context.get()
        );
    }

    
};

static void tick(Vblock_encoder* dut) {
    dut->clk = 0;
    dut->eval();

    dut->clk = 1;
    dut->eval();

    dut->clk = 0;
    dut->eval();
}

static void reset_model(Vblock_encoder* dut) {
    dut->in_valid = 0;
    dut->out_ready = 0;

    dut->reset = 1;

    tick(dut);
    tick(dut);

    dut->reset = 0;
    dut->eval();
}

static int32_t sign_extend(uint32_t value, int width) {
    const uint32_t mask = (1u << width) - 1;
    const uint32_t sign = 1u << (width - 1);

    value &= mask;

    if (value & sign)
        return static_cast<int32_t>(value)
             - static_cast<int32_t>(1u << width);

    return static_cast<int32_t>(value);
}

extern "C" {

void* codec_create() {
    auto* ctx = new CodecContext();

    reset_model(ctx->dut.get());

    return ctx;
}

void codec_destroy(void* handle) {
    auto* ctx = static_cast<CodecContext*>(handle);

    if (ctx == nullptr)
        return;

    ctx->dut->final();

    delete ctx;
}

int codec_encode_block(
    void* handle,

    uint8_t is_inter,
    uint8_t qp,

    const uint8_t* original,

    const uint8_t* top,
    const uint8_t* left,
    uint8_t top_valid,
    uint8_t left_valid,

    const uint8_t* window,
    const uint8_t* candidate_valid,

    int16_t* levels,
    uint8_t* reconstructed,
    int32_t* metadata
) {
    if (!handle || !original || !top || !left ||
        !window || !candidate_valid || !levels ||
        !reconstructed || !metadata || qp > 51)
        return -1;

    auto* ctx = static_cast<CodecContext*>(handle);
    auto* dut = ctx->dut.get();

    // Control inputs
    dut->is_inter = is_inter != 0;
    dut->qp = qp;

    dut->top_valid = top_valid != 0;
    dut->left_valid = left_valid != 0;

    // Original block
    for (int i = 0; i < 4; i++) {
        for (int j = 0; j < 4; j++) {
            dut->original[i][j] =
                original[i * 4 + j];
        }
    }

    // Intra reference pixels
    for (int i = 0; i < 4; i++) {
        dut->top[i] = top[i];
        dut->left[i] = left[i];
    }

    // Inter search window
    for (int i = 0; i < 12; i++) {
        for (int j = 0; j < 12; j++) {
            dut->window[i][j] =
                window[i * 12 + j];
        }
    }

    // Candidate validity mask
    for (int i = 0; i < 9; i++) {
        for (int j = 0; j < 9; j++) {
            dut->candidate_valid[i][j] =
                candidate_valid[i * 9 + j] != 0;
        }
    }

    // Start input transaction
    dut->in_valid = 1;
    dut->out_ready = 0;
    dut->eval();

    constexpr int TIMEOUT = 1000;
    int cycles = 0;

    // Wait for input readiness
    while (!dut->in_ready) {
        if (cycles >= TIMEOUT) {
            reset_model(dut);
            return -2;
        }

        tick(dut);
        cycles++;
    }

    // Input handshake
    tick(dut);
    cycles++;

    dut->in_valid = 0;
    dut->eval();

    // Wait for output validity
    while (!dut->out_valid) {
        if (cycles >= TIMEOUT) {
            reset_model(dut);
            return -2;
        }

        tick(dut);
        cycles++;
    }

    // Read prediction metadata
    metadata[0] = dut->best_found;
    metadata[1] = dut->best_mode;
    metadata[2] = sign_extend(dut->best_dy, 5);
    metadata[3] = sign_extend(dut->best_dx, 5);
    metadata[4] = dut->best_score;

    // Read valid encoding results
    if (dut->best_found) {
        for (int i = 0; i < 4; i++) {
            for (int j = 0; j < 4; j++) {

                levels[i * 4 + j] =
                    sign_extend(dut->levels[i][j], 14);

                reconstructed[i * 4 + j] =
                    dut->reconstructed[i][j];
            }
        }
    }

    // Output handshake
    dut->out_ready = 1;

    tick(dut);
    cycles++;

    dut->out_ready = 0;
    dut->eval();

    return cycles;
}

}