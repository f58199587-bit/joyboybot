#!/bin/bash

set -e

if [ "$(id -u)" -ne 0 ]; then
    SUDO="sudo"
else
    SUDO=""
fi

echo "📦 Updating system & installing dependencies..."
$SUDO apt-get update -y && $SUDO apt-get upgrade -y
$SUDO apt-get install -y --no-install-recommends \
    ffmpeg git neofetch apt-utils libmediainfo0v5 \
    libgl1 libglib2.0-0 fonts-noto-color-emoji \
    tmux python3-venv libzbar0 python3-pip sqlite3 net-tools lsof curl

$SUDO apt-get clean
$SUDO rm -rf /var/lib/apt/lists/*

# 2. Setup swap
if ! swapon --show | grep -q '/swapfile'; then
    echo "💾 Setting up swap (8GB)..."
    $SUDO fallocate -l 8G /swapfile
    $SUDO chmod 600 /swapfile
    $SUDO mkswap /swapfile
    $SUDO swapon /swapfile
    echo '/swapfile none swap sw 0 0' | $SUDO tee -a /etc/fstab
else
    echo "✅ Swapfile already exists."
fi

# 3. Configure memory management
echo "🧠 Configuring memory parameters..."
echo 'vm.swappiness=90' | $SUDO tee -a /etc/sysctl.conf
echo 'vm.vfs_cache_pressure=200' | $SUDO tee -a /etc/sysctl.conf
$SUDO sysctl -p

echo "📊 Memory Status:"
free -h

echo "🟢 Installing Nodejs 20..."
curl -fsSL https://deb.nodesource.com/setup_20.x | sudo -E bash -
$SUDO apt-get install -y nodejs

echo "🚀 Configuring Ulimits to 100000..."
LIMITS_CONF="/etc/security/limits.conf"
SYSTEMD_CONF="/etc/systemd/system.conf"
USER_CONF="/etc/systemd/user.conf"

echo "* soft nofile 100000" | $SUDO tee -a $LIMITS_CONF
echo "* hard nofile 100000" | $SUDO tee -a $LIMITS_CONF
echo "root soft nofile 100000" | $SUDO tee -a $LIMITS_CONF
echo "root hard nofile 100000" | $SUDO tee -a $LIMITS_CONF

echo "DefaultLimitNOFILE=100000" | $SUDO tee -a $SYSTEMD_CONF
echo "DefaultLimitNPROC=100000" | $SUDO tee -a $SYSTEMD_CONF
echo "DefaultLimitNOFILE=100000" | $SUDO tee -a $USER_CONF
echo "DefaultLimitNPROC=100000" | $SUDO tee -a $USER_CONF

$SUDO systemctl daemon-reexec

echo "⚡ Menginstall uv (Python Package Manager)..."
if ! command -v uv &> /dev/null; then
    curl -LsSf https://astral.sh/uv/install.sh | sh
    
    export PATH="$HOME/.local/bin:$PATH"
    echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.bashrc
    echo "✅ uv berhasil diinstall."
else
    echo "✅ uv sudah terinstall."
fi

echo "=================================================="
echo "✅ SETUP SYSTEM COMPLETED!"
echo "👉 Silakan logout dan login lagi, atau jalankan: source ~/.bashrc"
echo "👉 Lanjut jalankan: bash systemd.sh"
echo "=================================================="