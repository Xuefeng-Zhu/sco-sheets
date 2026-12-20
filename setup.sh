#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
repo=.runtime/sco-mcp
rev=9950f1372e3ac66295ab3f3f90287aed64151a6b
mkdir -p .runtime
if [[ ! -e "$repo" ]]; then
  git clone --no-checkout https://github.com/Xuefeng-Zhu/sco-mcp.git "$repo"
  git -C "$repo" checkout --detach "$rev"
fi
[[ "$(git -C "$repo" rev-parse HEAD)" == "$rev" && -z "$(git -C "$repo" status --porcelain --untracked-files=no)" ]] || { echo 'Unexpected SCO checkout' >&2; exit 1; }
(export COMPOSE_PROJECT_NAME=scosheets; cd "$repo"; ./setup.sh)
./install-ipm.sh
# A repeat setup must not undo a supplier update.
if [[ -e .runtime/offers/current-offers.csv ]]; then
  python3 -c 'from bridge.server import read_offers; print("Retaining delivered offers", read_offers(".runtime/offers/current-offers.csv"))'
else
  ./import-offers.sh
fi
