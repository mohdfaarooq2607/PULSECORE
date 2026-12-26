#!/usr/bin/env bash
set -e
# Run inside Ubuntu/WSL2 or another supported Linux environment.
python3 -m pip install --user --upgrade buildozer Cython
buildozer android debug
echo "APK output is in bin/"
