#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'if test -f "$tmp/probe"; then unlink "$tmp/probe"; fi; rmdir "$tmp"' EXIT
c++ -std=c++17 -O3 -mcpu=native -ffast-math -Wall -Wextra \
  -I../../ws_livox/src/FAST-LIVO2-master/include -isystem /usr/include/eigen3 -isystem /usr/include/pcl-1.12 \
  test_range_filter.cpp -o "$tmp/probe"
"$tmp/probe"
