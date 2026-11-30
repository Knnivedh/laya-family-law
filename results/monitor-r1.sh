#!/bin/bash
# Round 1 kernel monitor: poll status every 5 min, log, exit on COMPLETE/FAILED.
# Timeout after 30 polls (~2.5h). Writes to results/monitor-r1.log.
K=~/workspace/custom-connectors/custom.kaggle/bin/kaggle
LOG=~/workspace/laya-v71-work/results/monitor-r1.log
for i in $(seq 1 30); do
  ts=$(date '+%Y-%m-%d %H:%M:%S IST')
  st=$($K kernels status knnivedhbhat/laya-v71-hardcore-train 2>&1)
  echo "[$ts] poll $i: $st" | tee -a "$LOG"
  case "$st" in
    *COMPLETE*) echo "[$ts] COMPLETE" | tee -a "$LOG"; exit 0;;
    *FAILED*|*ERROR*) echo "[$ts] TERMINAL: $st" | tee -a "$LOG"; exit 1;;
  esac
  sleep 300
done
echo "[$(date '+%Y-%m-%d %H:%M:%S IST')] TIMEOUT after 30 polls" | tee -a "$LOG"
exit 2
