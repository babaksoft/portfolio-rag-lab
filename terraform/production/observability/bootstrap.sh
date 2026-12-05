#!/usr/bin/env bash
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive

apt-get update
apt-get install -y --no-install-recommends ca-certificates curl nginx
install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
chmod a+r /etc/apt/keyrings/docker.asc
cat > /etc/apt/sources.list.d/docker.sources <<'REPO'
Types: deb
URIs: https://download.docker.com/linux/ubuntu
Suites: noble
Components: stable
Architectures: amd64
Signed-By: /etc/apt/keyrings/docker.asc
REPO

rm -f /etc/nginx/sites-enabled/default
ln -sfn /etc/nginx/sites-available/portfolio-rag-observability /etc/nginx/sites-enabled/
nginx -t
systemctl enable nginx
systemctl restart nginx

systemctl daemon-reload
apt-get update
apt-get install -y --no-install-recommends docker-ce docker-ce-cli containerd.io docker-compose-plugin
systemctl daemon-reload
systemctl enable docker
systemctl restart docker
# A fresh host needs an operator's DHI registry login before starting Compose.
systemctl enable portfolio-rag-observability.service
