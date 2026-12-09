#!/bin/bash
# wait_and_run.sh <min free MB> <attempts> <hours> <done test> -- <command ...>
# Waits until the machine has at least <min free MB> available on three checks in a row (about 90 s), then runs the
# command. If the command did not finish (the <done test>, a shell condition, is false afterwards, e.g. because the
# RAM watchdog stopped the solver), it waits for RAM again and retries, up to <attempts> times or <hours>.
# Everything is logged to wait_and_run.log in the current folder.
#   ./wait_and_run.sh 2600 6 5 'grep -qx DONE run/setup.log && grep -q converged run/setup.log' -- ./fluent_run.sh run base.msh case.py
set -u
MIN=$1; TRIES=$2; HOURS=$3; DONE=$4; shift 5
END=$(( $(date +%s) + HOURS * 3600 ))
LOG=wait_and_run.log
avail() { powershell -NoProfile -Command "[int](Get-Counter '\Memory\Available MBytes').CounterSamples[0].CookedValue" | tr -d '\r'; }
for attempt in $(seq 1 "$TRIES"); do
  ok=0
  while [ "$(date +%s)" -lt "$END" ]; do
    a=$(avail); if [ "$a" -ge "$MIN" ]; then ok=$((ok + 1)); else ok=0; fi
    echo "$(date +%H:%M:%S) attempt $attempt: available $a MB (ok $ok/3)" >> $LOG
    [ $ok -ge 3 ] && break
    sleep 30
  done
  [ "$(date +%s)" -ge "$END" ] && { echo "$(date +%H:%M:%S) gave up: out of time" >> $LOG; exit 1; }
  "$@" >> $LOG 2>&1
  if eval "$DONE"; then echo "$(date +%H:%M:%S) done" >> $LOG; exit 0; fi
  echo "$(date +%H:%M:%S) attempt $attempt did not finish" >> $LOG
done
echo "$(date +%H:%M:%S) gave up: $TRIES attempts" >> $LOG; exit 1
