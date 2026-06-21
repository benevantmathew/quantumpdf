#!/bin/bash
set -euo pipefail
script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$script_dir"
rm -rf build dist quantumpdf.egg-info
uv run --with build python -m build
uv run --with twine twine check dist/*
uv run --with twine twine upload dist/*
