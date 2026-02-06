#!/bin/bash

echo "════════════════════════════════════════════════════════"
echo "🔍 PROCESS DUPLICATE CHECKER"
echo "════════════════════════════════════════════════════════"
echo ""

# Count total processes
TOTAL=$(ps aux | grep "bash start.sh" | grep -v grep | wc -l)
echo "📊 Total 'bash start.sh' processes: $TOTAL"
echo ""

# Group by folder
echo "📁 Processes grouped by folder:"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

declare -A folder_count

ps aux | grep "bash start.sh" | grep -v grep | awk '{print $2}' | while read pid; do
    folder=$(readlink -f /proc/$pid/cwd 2>/dev/null || echo "UNKNOWN")
    echo "$folder"
done | sort | uniq -c | sort -rn | while read count folder; do
    if [ "$count" -eq 1 ]; then
        printf "✅ %-50s -> %d process\n" "$folder" "$count"
    else
        printf "❌ %-50s -> %d processes (DUPLICATE!)\n" "$folder" "$count"
    fi
done

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "⚠️  DUPLICATE DETECTION"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

HAS_DUPLICATE=0

ps aux | grep "bash start.sh" | grep -v grep | awk '{print $2}' | while read pid; do
    readlink -f /proc/$pid/cwd 2>/dev/null
done | sort | uniq -c | while read count folder; do
    if [ "$count" -gt 1 ]; then
        HAS_DUPLICATE=1
        echo "❌ DUPLICATE: $folder has $count processes"
        
        # Show PIDs for this folder
        echo "   PIDs:"
        ps aux | grep "bash start.sh" | grep -v grep | awk '{print $2}' | while read pid; do
            check_folder=$(readlink -f /proc/$pid/cwd 2>/dev/null)
            if [ "$check_folder" = "$folder" ]; then
                uptime=$(ps -o etime= -p $pid 2>/dev/null | xargs)
                cpu=$(ps -o %cpu= -p $pid 2>/dev/null | xargs)
                mem=$(ps -o %mem= -p $pid 2>/dev/null | xargs)
                echo "   -> PID $pid (Uptime: $uptime, CPU: $cpu%, MEM: $mem%)"
            fi
        done
        echo ""
    fi
done

# Check if no duplicates found
if [ $HAS_DUPLICATE -eq 0 ]; then
    echo "✅ No duplicates detected! All services running normally."
fi

echo ""
echo "════════════════════════════════════════════════════════"
echo "💡 Tips:"
echo "  • To kill specific PID: kill -9 <PID>"
echo "  • To check systemd: systemctl status <service>"
echo "════════════════════════════════════════════════════════"