#!/bin/sh
# Build every recovered module and compare it with the game.
# Usage, from anywhere: tools/checkall.sh --out DIR [group ...]
# The groups and their host programs, unit paths, units and alias files are
# tools/modules.py. The default is every group. Prints one match line per group
# and runs addrcheck, casecheck and callcheck on the same build.
cd "$(dirname "$0")/.." || exit 1
exec python tools/checkall.py "$@"
