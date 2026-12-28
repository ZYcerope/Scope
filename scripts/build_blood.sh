#!/usr/bin/env sh
set -eu

root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
blood_bin=${BLOOD_BIN:-blood}
compiler=${BLOOD_CC:-clang}

if ! command -v "$blood_bin" >/dev/null 2>&1; then
    echo "The Blood compiler is not on PATH. Install Blood 0.0.25 or newer." >&2
    exit 1
fi

if ! command -v "$compiler" >/dev/null 2>&1; then
    echo "Clang 16 or newer is required to build the Blood specialist kernel." >&2
    exit 1
fi

cd "$root/blood"
"$blood_bin" check
"$blood_bin" test --engine vm
"$blood_bin" build scope_blood.exposure.exposure_report \
    --emit cdylib \
    --emit-header exposure.h \
    -o "$root/blood/libscope_blood.so"
echo "Built $root/blood/libscope_blood.so"
