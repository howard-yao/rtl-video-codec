VERILATOR := verilator
TOP       := block_encoder
BUILD_DIR := build/verilator

RTL := $(wildcard rtl/*.sv)
CPP := $(abspath sim/codec_wrapper.cpp)

.PHONY: all lint clean

all:
	mkdir -p $(BUILD_DIR)
	$(VERILATOR) --cc --exe --build -j 4 \
		--top-module $(TOP) \
		--Mdir $(BUILD_DIR) \
		-CFLAGS "-O3 -fPIC" \
		-LDFLAGS "-shared" \
		-o libcodec.so \
		$(RTL) $(CPP)

lint:
	$(VERILATOR) --lint-only -Wall \
		--top-module $(TOP) $(RTL)

clean:
	rm -rf build