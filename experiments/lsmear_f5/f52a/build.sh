#!/bin/bash
# F5-2a: builds nl2bch, nlcheck and bchsig. Reproducible from the repository alone:
#   - ASL (AMPL Solver Library, version 20170722) and the original IBEX AMPL reader are taken from the
#     repository history (plugins/ampl at commit fb9eb5b37, the last version of the IBEX AMPL plugin);
#   - IBEX is the frozen F4 prefix (same library as f4_run, freeze_v2n.txt).
# usage: build.sh <ibex_prefix> <work_dir> <out_bin_dir>
set -euo pipefail
PREFIX=$1; WORK=$2; OUT=$3
HERE=$(cd "$(dirname "$0")" && pwd); REPO=$(git -C "$HERE" rev-parse --show-toplevel)
mkdir -p "$WORK" "$OUT"
rm -rf "$WORK/plugin" "$WORK/asl"; mkdir -p "$WORK/plugin" "$WORK/asl"
git -C "$REPO" archive fb9eb5b37 plugins/ampl | tar -x -C "$WORK/plugin"
tar -xzf "$WORK/plugin/plugins/ampl/3rd/amplsolvers.tar.gz" -C "$WORK/asl"
# the two plugin files must be exactly the historical ones plus the documented patch
diff -u --label fb9eb5b37/ibex_AmplInterface.cpp --label f52a/ibex_AmplInterface.cpp "$WORK/plugin/plugins/ampl/src/system/ibex_AmplInterface.cpp" "$HERE/ibex_AmplInterface.cpp" > "$WORK/AmplInterface_cpp.diff" || true
diff -u --label fb9eb5b37/ibex_AmplInterface.h --label f52a/ibex_AmplInterface.h "$WORK/plugin/plugins/ampl/src/system/ibex_AmplInterface.h" "$HERE/ibex_AmplInterface.h" > "$WORK/AmplInterface_h.diff" || true
cmp -s "$WORK/AmplInterface_cpp.diff" "$HERE/AmplInterface_cpp.diff" && cmp -s "$WORK/AmplInterface_h.diff" "$HERE/AmplInterface_h.diff" \
  || { [ "${F52A_WRITE_DIFF:-0}" = 1 ] && cp "$WORK"/AmplInterface_*.diff "$HERE/" || { echo "patch differs from the recorded diff" >&2; exit 2; }; }
( cd "$WORK/asl/amplsolvers" && ./configurehere > ../configure.log 2>&1 && make CFLAGS="-O2 -fPIC -DNo_dtoa -fcommon" > ../make.log 2>&1 )
PC="env PKG_CONFIG_PATH=$PREFIX/share/pkgconfig pkg-config"
CXXF="-O2 -std=c++11 -DNDEBUG -I$WORK/asl -I$HERE $($PC --cflags ibex)"
LIBS="$($PC --libs ibex) $WORK/asl/amplsolvers/libamplsolvers.a -ldl"
g++ $CXXF "$HERE/nl2bch.cpp" "$HERE/ibex_AmplInterface.cpp" -o "$OUT/nl2bch" $LIBS
g++ $CXXF "$HERE/nlcheck.cpp" -o "$OUT/nlcheck" $LIBS
g++ -O2 -std=c++11 -DNDEBUG $($PC --cflags ibex) "$HERE/bchsig.cpp" -o "$OUT/bchsig" $($PC --libs ibex)
sha256sum "$OUT/nl2bch" "$OUT/nlcheck" "$OUT/bchsig" "$WORK/asl/amplsolvers/libamplsolvers.a"
