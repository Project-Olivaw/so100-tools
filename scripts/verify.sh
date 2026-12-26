#!/usr/bin/env bash
# Everything that can be checked without an arm.
#   scripts/verify.sh           all, with CAD and one simulated change (some minutes)
#   scripts/verify.sh --quick   without CAD and simulation (seconds)
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1
step() { printf '\n==> %s\n' "$*"; }
GUARD="$PWD/hardware/print/olivaw_print/guard.py"
heavy() { if [[ "$(uname)" == Darwin && -z "${OLIVAW_GUARD:-}" ]]; then python3 "$GUARD" "$@"; else shift 2; "$@"; fi; }

step "the name, in one place"
python3 scripts/rename.py --check

step "links between the pages"
python3 - <<'PY'
import pathlib, re, sys
bad = []
for f in [p for p in pathlib.Path(".").rglob("*.md") if ".venv" not in p.parts]:
    for t in re.findall(r"\]\(([^)#\s]+)(?:#[^)]*)?\)|src(?:set)?=\"([^\"]+)\"", f.read_text()):
        t = t[0] or t[1]
        if not t.startswith(("http", "mailto")) and not (f.parent / t).exists():
            bad.append(f"{f}: {t}")
sys.exit("\n".join(bad) if bad else 0)
PY

step "software: lints and tests"
(cd software && uv run -q ruff check . && uv run -q pytest -q)

step "model of the arm: kinematics and payload, two ways"
(cd sim && uv run -q ruff check . && uv run -q pytest -q)

if [[ "${1:-}" != "--quick" ]]; then
  step "CAD: collisions, contacts, play, strength, masses"
  hardware/cad/cad.sh check
  step "one change of tools in the simulator, everything as drawn"
  (cd sim && heavy 2 600 uv run -q python swap.py one)
fi
step "all green"
