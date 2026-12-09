#!/bin/bash
# fluent_run.sh <run folder> <mesh or case file, absolute or relative to the run folder> <setup script>
# Runs Ansys Fluent in batch mode on one case: serial (-t0), no GUI (-g), at below-normal priority. Fluent reads the
# mesh, then a one-line Python journal that exec()s the setup script with RUN_DIR set. The run ends when the setup
# script writes DONE on a line of its own in <run folder>/setup.log, when Fluent exits, or when the RAM watchdog
# (ram_watchdog.ps1, started beforehand on the same folder) logs STOPPED. Fluent's processes are then stopped:
# a journal's /exit is not reliable after a Python journal.
# Set FLUENT to the fluent.exe of another version.
set -u
RUN=$(cygpath -m "$(cd "$1" && pwd)")
SETUP=$(cygpath -m "$(cd "$(dirname "$3")" && pwd)/$(basename "$3")")
MESH=$2
FLUENT=${FLUENT:-"/c/Program Files/ANSYS Inc/v261/fluent/ntbin/win64/fluent.exe"}
PROCS='^(fluent|cx\d+|fl\d+|fl_mpi\d+)$'
cd "$1"
# one line only: Fluent feeds a .py journal to its console line by line, and an indented block breaks it
echo "RUN_DIR = r'$RUN'; exec(open(r'$SETUP').read())" > run1.py
printf '/file/read-case %s\n/file/read-journal run1.py\n' "$MESH" > run.jou
rm -f setup.log
touch watchdog.log; START=$(( $(wc -l < watchdog.log) + 1 ))
"$FLUENT" 3d -g -t0 -i run.jou > fluent.log 2>&1 &
sleep 20
powershell -NoProfile -Command "Get-Process | Where-Object { \$_.Name -match '$PROCS' } | ForEach-Object { \$_.PriorityClass = 'BelowNormal' }" 2>/dev/null
while ! grep -qx DONE setup.log 2>/dev/null; do
  sleep 10
  if tail -n +$START watchdog.log | grep -q STOPPED; then echo "stopped by the RAM watchdog"; break; fi
  if ! powershell -NoProfile -Command "if (@(Get-Process | Where-Object { \$_.Name -match '$PROCS' }).Count) {exit 0} else {exit 1}"; then
    echo "Fluent ended"; break
  fi
done
sleep 5
powershell -NoProfile -Command "Get-Process | Where-Object { \$_.Name -match '^(fluent|cx\d+|fl\d+|fl_mpi\d+)$' } | Stop-Process -Force" 2>/dev/null
echo "finished"; tail -3 setup.log 2>/dev/null
