#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"

echo "[1/4] Memperbarui paket Termux..."
pkg update -y && pkg upgrade -y

echo "[2/4] Menginstall Python, FFmpeg, dan Git..."
pkg install -y python ffmpeg git

echo "[3/4] Menginstall yt-dlp..."
pip install --upgrade yt-dlp

if [ ! -d "$HOME/storage" ]; then
  echo "[4/4] Meminta izin akses penyimpanan Android..."
  termux-setup-storage || true
fi

mkdir -p "$HOME/bin"
cat > "$HOME/bin/termux-url-opener" <<EOF
#!/data/data/com.termux/files/usr/bin/bash
SHAREDL_DIR="$REPO_DIR" exec "$REPO_DIR/termux/termux-url-opener" "\$1"
EOF
chmod +x "$REPO_DIR/termux/termux-url-opener"
chmod +x "$HOME/bin/termux-url-opener"

echo ""
echo "=========================================="
echo "Setup ShareDL Termux selesai!"
echo "Repo: $REPO_DIR"
echo "Hasil download: /sdcard/Download/ShareDL"
echo "Cara pakai: Share link dari YouTube/TikTok/IG/X -> pilih Termux."
echo "=========================================="
