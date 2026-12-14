# Builds the F4 programs against IBEX built from this branch (exp/lsmear-f4).
#   f4_run : original LSmear by default, options --v2 (F3) and --v2n (V2-N, implies --v2), C1 always off
#   f4_toy : small hand-computable examples of V2-N (PREREG_F4.md section 4, T)
# Usage: make IBEX_F4=/path/prefix OUT=/path/bin [f4_run|f4_toy]
IBEX_F4  ?= $(error set IBEX_F4 to the install prefix of IBEX built from this branch)
OUT      ?= bin
CXXFLAGS ?= -O3 -DNDEBUG -std=c++11
PC = PKG_CONFIG_PATH=$(IBEX_F4)/share/pkgconfig pkg-config

f4_run: $(OUT)/f4_run
f4_toy: $(OUT)/f4_toy

$(OUT)/f4_run: f4_run.cpp
	mkdir -p $(OUT)
	$(CXX) $(CXXFLAGS) $< -o $@ $$($(PC) --cflags --libs ibex)

$(OUT)/f4_toy: f4_toy.cpp
	mkdir -p $(OUT)
	$(CXX) $(CXXFLAGS) $< -o $@ $$($(PC) --cflags --libs ibex)

clean:
	rm -f $(OUT)/f4_run $(OUT)/f4_toy

.PHONY: f4_run f4_toy clean
