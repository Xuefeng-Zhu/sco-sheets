#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
dc() { docker compose -p scosheets -f .runtime/sco-mcp/compose.yaml "$@"; }
dc exec -T sco mkdir -p /tmp/sheets-ipm
dc cp module.xml sco:/tmp/sheets-ipm/module.xml
dc cp iris sco:/tmp/sheets-ipm/
dc exec -T sco iris session IRIS -U SC <<'IRIS' | tee .runtime/sheets-ipm.log
zpm "load /tmp/sheets-ipm"
write !,"SHEETS-WEB=",##class(ScoSheets.API).Web(),!
halt
IRIS
grep -q 'Activate SUCCESS' .runtime/sheets-ipm.log
grep -q '^SHEETS-WEB=1' .runtime/sheets-ipm.log
