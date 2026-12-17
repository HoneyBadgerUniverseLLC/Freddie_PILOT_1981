#!/bin/sh
set -e
cd "$(dirname "$0")"
if [ ! -x .venv/bin/python ]; then
  echo "Set up .venv and install requirements.txt first; see README.md."
  exit 1
fi
exec .venv/bin/python -u run_4k.py "$@"
