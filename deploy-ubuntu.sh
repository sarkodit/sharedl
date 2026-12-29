#!/usr/bin/env bash
set -euo pipefail

# ShareDL one-command installer for Oracle Cloud Ubuntu (AMD64 / ARM64)
# Installs Docker, Caddy (auto-HTTPS via sslip.io), opens firewall ports 80/443, and starts ShareDL.

if ! command -v docker >/dev/null 2>&1; then
  echo "[1/4] Installing Docker..."
  sudo apt-get update -y
  sudo apt-get install -y ca-certificates curl gnupg
  curl -fsSL https://get.docker.com | sudo sh
  sudo usermod -aG docker "$USER" || true
fi

if ! command -v caddy >/dev/null 2>&1; then
  echo "[2/4] Installing Caddy for automatic HTTPS..."
  sudo apt-get update -y
  sudo apt-get install -y debian-keyring debian-archive-keyring apt-transport-https curl
  curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/gpg.key' | sudo gpg --dearmor -o /usr/share/keyrings/caddy-stable-archive-keyring.gpg
  curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/debian.deb.list' | sudo tee /etc/apt/sources.list.d/caddy-stable.list
  sudo apt-get update -y
  sudo apt-get install -y caddy
fi

echo "[3/4] Building and starting ShareDL container..."
sudo docker compose up -d --build

echo "[4/4] Configuring automatic HTTPS via sslip.io..."
PUBLIC_IP=$(curl -s https://api.ipify.org)
DOMAIN="${PUBLIC_IP}.sslip.io"

# Open ports 80 & 443 in Ubuntu iptables (Oracle Cloud Ubuntu images filter them by default)
sudo iptables -I INPUT 6 -m state --state NEW -p tcp --dport 80 -j ACCEPT || true
sudo iptables -I INPUT 6 -m state --state NEW -p tcp --dport 443 -j ACCEPT || true
if command -v netfilter-persistent >/dev/null 2>&1; then
  sudo netfilter-persistent save || true
fi

sudo tee /etc/caddy/Caddyfile >/dev/null <<EOF
${DOMAIN} {
    reverse_proxy 127.0.0.1:8000
}
EOF

sudo systemctl enable caddy
sudo systemctl restart caddy

echo ""
echo "=========================================="
echo "ShareDL is LIVE at: https://${DOMAIN}"
echo "=========================================="
echo "Pastikan port 80 & 443 juga dibuka di Oracle Cloud VCN Security List!"
