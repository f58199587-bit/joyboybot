#!/bin/bash

SERVICE_NAME=$(basename "$(pwd)")
REPO_DIR="$(pwd)"
VENV_DIR="$REPO_DIR/.venv"
ENV_FILE="$REPO_DIR/.env"
KEY_FILE="$VENV_DIR/${SERVICE_NAME}.key"

if ! command -v uv &> /dev/null; then
    echo "❌ Error: 'uv' belum terinstall!"
    echo "👉 Jalankan 'bash setup.sh' terlebih dahulu."
    exit 1
fi

echo "📦 Sinkronisasi dependencies dengan uv (Strict Mode)..."
chmod +x start.sh
uv sync --frozen 

echo "🔍 Mengecek Playwright..."
if uv run python -c "
from playwright import sync_api
try:
    with sync_api.sync_playwright() as p:
        p.chromium.launch().close()
    print('SUCCESS')
except:
    print('FAILED')
" 2>/dev/null | grep -q SUCCESS; then
    echo "✅ Playwright OK"
else
    echo "🌐 Menginstall Playwright binaries..."
    uv run playwright install chromium --with-deps
fi

if [ ! -f "$KEY_FILE" ]; then
    echo "🔐 Masukkan kunci enkripsi untuk database:"
    read -s -p "> " user_key
    echo
    echo "$user_key" > "$KEY_FILE"
    chmod 600 "$KEY_FILE"
else
    echo "ℹ️ File kunci sudah ada."
fi

if [ -f "$ENV_FILE" ]; then
    ENV_LINE="EnvironmentFile=$ENV_FILE"
else
    ENV_LINE=""
    echo "⚠️ Tidak ada .env"
fi

if systemctl is-active --quiet $SERVICE_NAME; then
    echo "🛑 Menghentikan service lama..."
    sudo systemctl stop $SERVICE_NAME
    sleep 2
    sudo pkill -f "bash start.sh" || true
    sudo pkill -f "python.*$SERVICE_NAME" || true
    sleep 1
fi

echo "🔧 Membuat systemd service..."
sudo tee /etc/systemd/system/$SERVICE_NAME.service > /dev/null <<EOF
[Unit]
Description=Userbot - $SERVICE_NAME
After=network.target

[Service]
Type=simple
User=$USER
WorkingDirectory=$REPO_DIR
$ENV_LINE
Environment=DB_KEY_FILE=$KEY_FILE
Environment=PYTHONUNBUFFERED=1
Environment=PATH=$HOME/.local/bin:$VENV_DIR/bin:/usr/local/bin:/usr/bin:/bin

# Start command
ExecStart=$REPO_DIR/start.sh

# Restart policy
Restart=always
RestartSec=5

# Process management
KillMode=mixed
KillSignal=SIGTERM
TimeoutStopSec=30
FinalKillSignal=SIGKILL

# Resource limits (opsional tapi recommended)
LimitNOFILE=65536
LimitNPROC=4096

[Install]
WantedBy=multi-user.target
EOF

echo "🔄 Reload systemd dan mengaktifkan service $SERVICE_NAME..."
sudo systemctl daemon-reload
sudo systemctl enable $SERVICE_NAME
sudo systemctl restart $SERVICE_NAME

echo "✅ Service '$SERVICE_NAME' berhasil dibuat dan dijalankan!"
echo ""
echo "📊 Status service:"
sudo systemctl status $SERVICE_NAME --no-pager

echo ""
echo "💡 Useful commands:"
echo "  sudo systemctl status $SERVICE_NAME    → Cek status"
echo "  sudo systemctl restart $SERVICE_NAME   → Restart service"
echo "  sudo systemctl stop $SERVICE_NAME      → Stop service"
echo "  sudo journalctl -u $SERVICE_NAME -f    → Live logs"