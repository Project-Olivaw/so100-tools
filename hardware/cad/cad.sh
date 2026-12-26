#!/usr/bin/env bash
# Rebuilds the CAD outputs from ../params.toml and checks them. Needs uv.
#   ./cad.sh          build, then check
#   ./cad.sh build    only build        ./cad.sh check    only check
#   ./cad.sh pictures [tools|exploded|section|rack]    draws docs/img
# One heavy job at a time: guard.py waits for its turn and stops a job that eats the memory.
set -euo pipefail
cd "$(dirname "$0")"
guard() { if [ -n "${OLIVAW_GUARD:-}" ]; then shift 2; "$@"; else python3 ../print/olivaw_print/guard.py "$@"; fi; }      # inside a guarded job: already our turn
run() { guard "$1" 900 uv run -q --python 3.12 --with cadquery --with fonttools --with shapely --with trimesh --with rtree --with scipy --with networkx --with pyvista --with pillow python "${@:2}"; }
case "${1:-all}" in
  build) run 4 build.py ;;
  check) run 4 check.py ;;
  all) run 4 build.py; run 4 check.py ;;
  pictures) run 4 pictures.py "${@:2}" ;;
  *) echo "usage: ./cad.sh [build|check|pictures]"; exit 1 ;;
esac
