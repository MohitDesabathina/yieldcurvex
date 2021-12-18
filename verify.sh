#!/bin/sh
set -eu
cd "$(dirname "$0")"
export HOME="$PWD/.runtime" TMPDIR="$PWD/.runtime" OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1
case "${1:-fast}" in full|fast) ;; *) exit 2;; esac
.venv/bin/python -m pytest -q
if [ "${1:-fast}" = full ]; then . ./tools.sh; .venv/bin/python scripts/browser.py; fi
