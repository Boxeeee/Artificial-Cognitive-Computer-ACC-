#!/bin/sh
set -eu

command -v sby >/dev/null 2>&1 || {
    echo "error: SymbiYosys (sby) is required" >&2
    exit 127
}
command -v yosys >/dev/null 2>&1 || {
    echo "error: Yosys is required" >&2
    exit 127
}
if ! command -v cvc4 >/dev/null 2>&1; then
    command -v cvc5 >/dev/null 2>&1 || {
        echo "error: CVC5 (or CVC4) is required" >&2
        exit 127
    }
    solver_dir="${TMPDIR:-/tmp}/acc-qra-formal-tools"
    mkdir -p "$solver_dir"
    ln -sf "$(command -v cvc5)" "$solver_dir/cvc4"
    PATH="$solver_dir:$PATH"
    export PATH
fi

command -v cvc4 >/dev/null 2>&1 || {
    echo "error: Yosys-SMTBMC cannot find CVC4/CVC5" >&2
    exit 127
}

repo_root=$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)
cd "$repo_root"
exec sby -f --prefix "${TMPDIR:-/tmp}/acc-qra-node-formal" \
    hardware/formal/qra_node_unit.sby
