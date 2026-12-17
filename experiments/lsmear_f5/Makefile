# Builds the F5-1 probe program against IBEX built from this branch (exp/lsmear-f5).
#   f51_run : without --plan, identical to f4_run for V1 and V2 (test I2); with --plan, replay of a
#             logged F4 run with same-box probes (PREREG_F5-1.md)
# Usage: make IBEX_F5=/path/prefix OUT=/path/bin f51_run
IBEX_F5  ?= $(error set IBEX_F5 to the install prefix of IBEX built from this branch)
OUT      ?= bin
CXXFLAGS ?= -O3 -DNDEBUG -std=c++11
PC = PKG_CONFIG_PATH=$(IBEX_F5)/share/pkgconfig pkg-config

f51_run: $(OUT)/f51_run

$(OUT)/f51_run: f51_run.cpp
	mkdir -p $(OUT)
	$(CXX) $(CXXFLAGS) $< -o $@ $$($(PC) --cflags --libs ibex)

clean:
	rm -f $(OUT)/f51_run

.PHONY: f51_run clean
