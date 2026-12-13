# Builds the experiment runner against two IBEX installations:
#   lbhist_run_base : unmodified IBEX (commit 6d13d4b, branch variables), no logging
#   lbhist_run_exp  : instrumented IBEX (branch exp/lsmear-lbhist), --log available
#
# Usage: make IBEX_BASE=/path/prefix-base IBEX_EXP=/path/prefix-exp OUT=/path/bin

IBEX_BASE ?= $(error set IBEX_BASE to the install prefix of the unmodified IBEX)
IBEX_EXP  ?= $(error set IBEX_EXP to the install prefix of the instrumented IBEX)
OUT       ?= bin
CXXFLAGS  ?= -O3 -DNDEBUG -std=c++11

PC_BASE = PKG_CONFIG_PATH=$(IBEX_BASE)/share/pkgconfig pkg-config
PC_EXP  = PKG_CONFIG_PATH=$(IBEX_EXP)/share/pkgconfig pkg-config

all: $(OUT)/lbhist_run_base $(OUT)/lbhist_run_exp

$(OUT)/lbhist_run_base: lbhist_run.cpp
	mkdir -p $(OUT)
	$(CXX) $(CXXFLAGS) $< -o $@ $$($(PC_BASE) --cflags --libs ibex)

$(OUT)/lbhist_run_exp: lbhist_run.cpp
	mkdir -p $(OUT)
	$(CXX) $(CXXFLAGS) -DLBHIST $< -o $@ $$($(PC_EXP) --cflags --libs ibex)

clean:
	rm -f $(OUT)/lbhist_run_base $(OUT)/lbhist_run_exp

.PHONY: all clean
