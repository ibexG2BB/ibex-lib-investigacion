# Builds the F2 runner against IBEX built from this branch (exp/lsmear-f2).
#   f2_run     : passive instrumentation only (F2a, counters), no --c1
#   f2_run_c1  : same + option --c1 (F2b), needs the library with LSmear::set_keep_goal_row
#   f2_toy     : small controlled examples (F2a split example, F2b audit / toy)
# Usage: make IBEX_F2=/path/prefix OUT=/path/bin [f2_run|f2_run_c1|f2_toy]
IBEX_F2  ?= $(error set IBEX_F2 to the install prefix of IBEX built from this branch)
OUT      ?= bin
CXXFLAGS ?= -O3 -DNDEBUG -std=c++11
PC = PKG_CONFIG_PATH=$(IBEX_F2)/share/pkgconfig pkg-config

f2_run: $(OUT)/f2_run
f2_run_c1: $(OUT)/f2_run_c1
f2_toy: $(OUT)/f2_toy

$(OUT)/f2_run: f2_run.cpp
	mkdir -p $(OUT)
	$(CXX) $(CXXFLAGS) $< -o $@ $$($(PC) --cflags --libs ibex)

$(OUT)/f2_run_c1: f2_run.cpp
	mkdir -p $(OUT)
	$(CXX) $(CXXFLAGS) -DF2_C1 $< -o $@ $$($(PC) --cflags --libs ibex)

$(OUT)/f2_toy: f2_toy.cpp
	mkdir -p $(OUT)
	$(CXX) $(CXXFLAGS) $(TOYFLAGS) $< -o $@ $$($(PC) --cflags --libs ibex)

clean:
	rm -f $(OUT)/f2_run $(OUT)/f2_run_c1 $(OUT)/f2_toy

.PHONY: f2_run f2_run_c1 f2_toy clean
