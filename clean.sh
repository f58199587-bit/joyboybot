#!/bin/bash

# Simple cleanup script for Telegram
echo "======================================"
echo "          🚀 SYSTEM CLEANER          "
echo "           Powered by DEVS           "
echo "======================================"

echo ""
echo "🕐 Starting cleanup process..."
echo ""

# List files to be cleaned
echo "🗑️ Targets for cleanup:"
echo "  • Session files"
echo "  • Cache directories" 
echo "  • Temporary files"
echo "  • Download cache"
echo "  • Log files"
echo "  • Media files"
echo "  • Pycache directories"
echo ""

# Start cleaning
echo "🧹 Cleaning in progress..."
rm -rf extracted_db *.jpg *.png *.raw src/*session* __pycache__ *tmp* downloads/* log-restart.txt *.mp3 *.mp4 *.unknown* *.errors* output tmp/* *.zip *.webm unknown_errors.txt .output logs.txt* 2>/dev/null

echo ""
echo "======================================"
echo "           ✅ CLEANUP DONE!          "
echo "     All junk files removed! 🎉      "
echo "======================================"

echo ""
echo "📁 Current directory contents:"
echo "--------------------------------------"

# Simple file listing with emojis
ls -la | grep -v "^total" | while read line; do
    if [[ $line == d* ]]; then
        echo "📁 $line"
    elif [[ $line == -*x* ]]; then
        echo "⚡ $line"
    else
        echo "📄 $line"
    fi
done

echo "--------------------------------------"

# Disk space info
echo ""
echo "💾 Disk space after cleanup:"
df -h . | awk 'NR==2 {printf "📦 Used: %s/%s (%s)\n", $3, $2, $5}'

# Final stats
echo ""
echo "📊 Cleanup Summary:"
echo "  ✅ Cache files removed"
echo "  ✅ Temporary data cleared" 
echo "  ✅ Session files deleted"
echo "  ✅ Download cache cleaned"
echo ""
echo "✨ System cleaned successfully!"
echo "🚀 Ready for next mission!"
echo ""