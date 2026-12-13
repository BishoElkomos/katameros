#!/usr/bin/env bash
# One command for everything: build, test, check.
# SPDX-License-Identifier: MIT — Copyright (c) 2026 Bishoy El Komos
set -euo pipefail
cd "$(dirname "$0")"

case "${1:-all}" in
  build)  python3 -m generator.cli build ;;
  test)   python3 -m unittest discover -s tests -v ;;
  check)  python3 -m generator.cli check ;;
  verify) shift; python3 -m generator.cli verify "$@" ;;
  all)
    python3 -m unittest discover -s tests
    python3 -m generator.cli build
    python3 -m generator.cli check
    ;;
  *) echo "usage: ./run.sh [build|test|check|verify|all]" >&2; exit 2 ;;
esac
