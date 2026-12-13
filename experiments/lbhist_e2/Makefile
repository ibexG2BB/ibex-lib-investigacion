# Builds the E2 runner against the IBEX of this branch (exp/lsmear-e2).
# Usage: make IBEX_E2=/path/prefix-e2 OUT=/path/bin
IBEX_E2  ?= $(error set IBEX_E2 to the install prefix of IBEX built from this branch)
OUT      ?= bin
CXXFLAGS ?= -O3 -DNDEBUG -std=c++11

$(OUT)/e2_run: e2_run.cpp
	mkdir -p $(OUT)
	$(CXX) $(CXXFLAGS) $< -o $@ $$(PKG_CONFIG_PATH=$(IBEX_E2)/share/pkgconfig pkg-config --cflags --libs ibex)

clean:
	rm -f $(OUT)/e2_run

.PHONY: clean
