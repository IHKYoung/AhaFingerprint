#!/bin/sh
set -eu
cd "$(dirname "$0")"
python3 -B fp.py build
open local/index.html
