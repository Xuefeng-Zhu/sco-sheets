#!/usr/bin/env bash
# A one-batch example on the disposable Sheets host. USER is separate from SC.
set -euo pipefail
cd "$(dirname "$0")"
dc() { docker compose -p scosheets -f .runtime/sco-mcp/compose.yaml "$@"; }
input=${1:-data/capacity.csv}
test -s "$input"
stage=$(mktemp -d .runtime/offers.XXXXXXXX)
batch="$(basename "$stage").csv"
wheel="$stage/sdk.whl"
curl -fsSL --retry 2 https://files.pythonhosted.org/packages/6f/4f/78be7dfd8b45d903f4778bc8a251f1e1ebe1ed361427436ab49b7ea762b0/intersystems_pyprod-0.2.0-py3-none-any.whl -o "$wheel"
if command -v sha256sum >/dev/null; then
  checksum=(sha256sum)
else
  checksum=(shasum -a 256)
fi
echo "843b6384d3fbb04462795c83d6638e400d60fcc383c64e9d0dd3a1acf391243b  $wheel" | "${checksum[@]}" -c -
dc cp "$wheel" sco:/tmp/sheets-sdk.whl
dc cp pyprod/offers.py sco:/tmp/offers.py
dc exec -T sco sh -ec 'mkdir -p /tmp/sheets-feed/drop /tmp/sheets-feed/inbox; python3 -m zipfile -e /tmp/sheets-sdk.whl /tmp/sheets-sdk'
dc exec -T sco iris session IRIS -U USER <<'IRIS' > "$stage/load.log"
if ##class(Ens.Director).IsProductionRunning() write "USER already busy" halt
do ##class(%SYS.Python).Shell()
import sys
sys.path.insert(0,"/tmp/sheets-sdk")
from intersystems_pyprod import _parser
_parser.main(["/tmp/offers.py"])
quit()
set sc=##class(Ens.Director).StartProduction("SheetsFeed.Offers") do $system.Status.DisplayError(sc) if sc write "OFFERS STARTED",!
halt
IRIS
grep -q '^OFFERS STARTED' "$stage/load.log" || { echo "Check $stage/load.log"; exit 1; }
stop() {
  dc exec -T sco iris session IRIS -U USER <<'IRIS'
if ##class(Ens.Director).GetActiveProductionName()="SheetsFeed.Offers" do $system.Status.DisplayError(##class(Ens.Director).StopProduction(10))
halt
IRIS
}
trap stop EXIT
grep -q 'Load finished successfully' "$stage/load.log"
dc cp "$input" "sco:/tmp/sheets-feed/$batch"
dc exec -T sco sh -ec '
  cd /tmp/sheets-feed
  mv "$1" drop/
  for i in $(seq 1 40); do
    for f in inbox/"$1"*; do
      if test -s "$f"; then cat "$f"; exit 0; fi
    done
    sleep 1
  done
  exit 1
' sh "$batch" > "$stage/received.csv"
cmp "$input" "$stage/received.csv"
python3 - "$stage/received.csv" <<'PY'
import sys
from bridge.server import read_offers
print("Validated PyProd delivery for Plan C36:C39", read_offers(sys.argv[1]))
PY
# Expose only the validated supplier batch to the non-root bridge.
install -d -m 755 .runtime/offers
chmod 644 "$stage/received.csv"
mv "$stage/received.csv" .runtime/offers/current-offers.csv
