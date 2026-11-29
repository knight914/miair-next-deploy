#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
command -v git >/dev/null
command -v python3 >/dev/null
command -v patch >/dev/null
if [ -e .build/upstream ]; then
  echo '.build/upstream already exists; refusing to overwrite. Use another fresh clone.' >&2
  exit 1
fi
mkdir -p .build
# Public source only; no credentials are requested or copied.
git init -q .build/upstream
git -C .build/upstream remote add origin https://github.com/deerwan/miair-next.git
git -C .build/upstream fetch --depth 1 origin d052ff5e2cfa3f3f6383ac92d4d2a709d4a128bb
git -C .build/upstream checkout --detach FETCH_HEAD
python3 scripts/verify.py before
patch --batch --fuzz=0 -d .build/upstream -p1 < patches/compat.patch
python3 scripts/verify.py after
printf '\nPrepared pinned source with all four compatibility patches.\n'
