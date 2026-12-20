#!/usr/bin/env bash
# Fresh Sandcovery Amazon Linux demo only. The caller stages just this script,
# setup scripts, IPM module and server.py in a private directory on the selected box.
set -euo pipefail
cd "$(dirname "$0")"
if [[ $(uname -sm) != "Linux x86_64" || $EUID != 0 || -e /opt/sco-sheets ||
      -e /etc/systemd/system/sco-sheets.service ]]; then
  echo 'Use a fresh x86-64 demo box.' >&2
  exit 1
fi
umask 022
if ! command -v git >/dev/null; then dnf install -y git; fi
if ! docker compose version; then
  mkdir -p /usr/local/lib/docker/cli-plugins
  base=https://github.com/docker/compose/releases/download/v2.39.4
  curl -fsSL --retry 3 "$base/docker-compose-linux-x86_64" -o docker-compose-linux-x86_64
  curl -fsSL --retry 3 "$base/docker-compose-linux-x86_64.sha256" | sha256sum -c -
  install -m 755 docker-compose-linux-x86_64 /usr/local/lib/docker/cli-plugins/docker-compose
fi
# The SCO container needs to traverse the bind mount's parent directories.
mkdir /opt/sco-sheets-data
install -m 755 setup.sh install-ipm.sh import-offers.sh /opt/sco-sheets-data/
install -D -m 644 server.py /opt/sco-sheets-data/bridge/server.py
install -D -m 644 offers.py /opt/sco-sheets-data/pyprod/offers.py
install -D -m 644 capacity.csv /opt/sco-sheets-data/data/capacity.csv
install -d /opt/sco-sheets-data/iris/ScoSheets
install -m 644 module.xml /opt/sco-sheets-data/
install -m 644 API.cls Capacity.cls /opt/sco-sheets-data/iris/ScoSheets/
/opt/sco-sheets-data/setup.sh
umask 077
install -m 700 -d /opt/sco-sheets/bridge
install -m 600 server.py /opt/sco-sheets/bridge/server.py
python3 -c 'import secrets; print("SCO_PASSWORD=SYS"); print("SHEETS_TOKEN=" + secrets.token_hex(32))' > /opt/sco-sheets/bridge.env
cat >/etc/systemd/system/sco-sheets.service <<'UNIT'
[Unit]
Description=SCO Sheets approval bridge
After=docker.service network-online.target
[Service]
User=sco-sheets
WorkingDirectory=/opt/sco-sheets
EnvironmentFile=/opt/sco-sheets/bridge.env
Environment=SHEETS_OFFERS_FILE=/opt/sco-sheets-data/.runtime/offers/current-offers.csv
ExecStart=/usr/bin/python3 -B /opt/sco-sheets/bridge/server.py
Restart=on-failure
RestartSec=3
NoNewPrivileges=true
PrivateTmp=true
ProtectHome=true
[Install]
WantedBy=multi-user.target
UNIT
cat > /opt/sco-sheets/nginx.conf <<'CONF'
worker_processes 1;
events { worker_connections 128; }
http {
  access_log off;
  server_tokens off;
  limit_req_zone $server_name zone=approvals:1m rate=2r/s;
  server {
    listen 8788;
    client_max_body_size 4k;
    client_body_timeout 8s;
    client_header_timeout 8s;
    location = /approve {
      if ($request_method != POST) { return 405; }
      limit_req zone=approvals burst=5 nodelay;
      proxy_pass http://127.0.0.1:8787/approve;
      proxy_set_header Host localhost;
      proxy_set_header Connection close;
      proxy_connect_timeout 3s;
      proxy_read_timeout 50s;
      proxy_next_upstream off;
    }
    location / { return 404; }
  }
}
CONF
id -u sco-sheets >/dev/null 2>&1 || useradd --system --shell /sbin/nologin sco-sheets
chown root:sco-sheets /opt/sco-sheets /opt/sco-sheets/bridge /opt/sco-sheets/bridge/server.py
chmod 750 /opt/sco-sheets /opt/sco-sheets/bridge
chmod 640 /opt/sco-sheets/bridge/server.py
install -d -m 700 -o sco-sheets /opt/sco-sheets/.runtime
systemctl daemon-reload
systemctl enable --now sco-sheets
docker run -d --restart unless-stopped --name sheets-ingress --network host -v /opt/sco-sheets/nginx.conf:/etc/nginx/nginx.conf:ro nginx:stable-alpine@sha256:83cc137be6094da4a311e2882a048eb15d463ff06250f4c05dd611d27468bdce
sleep 1
systemctl is-active sco-sheets
test "$(curl -s -o /dev/null -w '%{http_code}' -X POST http://127.0.0.1:8788/approve)" = 401
