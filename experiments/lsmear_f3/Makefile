# Builds the F3 runner against IBEX built from this branch (exp/lsmear-f3).
#   f3_run : original LSmear by default, option --v2 (canonical LSmear), C1 always off
# Usage: make IBEX_F3=/path/prefix OUT=/path/bin f3_run
IBEX_F3  ?= $(error set IBEX_F3 to the install prefix of IBEX built from this branch)
OUT      ?= bin
CXXFLAGS ?= -O3 -DNDEBUG -std=c++11
PC = PKG_CONFIG_PATH=$(IBEX_F3)/share/pkgconfig pkg-config

f3_run: $(OUT)/f3_run

$(OUT)/f3_run: f3_run.cpp
	mkdir -p $(OUT)
	$(CXX) $(CXXFLAGS) $< -o $@ $$($(PC) --cflags --libs ibex)

clean:
	rm -f $(OUT)/f3_run

.PHONY: f3_run clean
