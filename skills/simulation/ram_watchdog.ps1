# RAM watchdog for a solver run. Every few seconds it logs the free RAM and the memory of the solver's processes. If
# free RAM falls below the limit, it stops the solver's processes (only those) and writes STOPPED to the log.
# It ends when a file named stop.flag appears in the log's folder.
#
#   powershell -NoProfile -ExecutionPolicy Bypass -File ram_watchdog.ps1 -Dir <run folder> [-LimitMB 700]
#
# -Pattern is a regex on process names; the default matches Ansys Fluent's processes. A process holding less than
# -MinMB is ignored: an orphan left by an earlier run that Windows will not stop would otherwise trigger a STOPPED
# line on every pass.
param([string]$Dir = (Get-Location).Path,
      [int]$LimitMB = 700,
      [int]$MinMB = 20,
      [int]$Seconds = 3,
      [string]$Pattern = '^(fluent|cx\d+|fl\d+|fl_mpi\d+|fluent_mpi.*|mpiexec|smpd|hydra_pmi_proxy)$')
$log = Join-Path $Dir 'watchdog.log'
while (-not (Test-Path (Join-Path $Dir 'stop.flag'))) {
    $free = [int]((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory / 1KB)
    $fp = @(Get-Process | Where-Object { $_.Name -match $Pattern -and $_.WorkingSet64 -gt $MinMB * 1MB })
    $fmb = [int](($fp | Measure-Object WorkingSet64 -Sum).Sum / 1MB)
    Add-Content $log ("{0:HH:mm:ss} free {1} MB, solver {2} MB ({3} procs)" -f (Get-Date), $free, $fmb, $fp.Count)
    if ($free -lt $LimitMB -and $fp.Count -gt 0) {
        $fp | Stop-Process -Force -ErrorAction SilentlyContinue
        Start-Sleep -Seconds 1
        $left = @($fp | Where-Object { -not $_.HasExited }).Count
        Add-Content $log ("{0:HH:mm:ss} STOPPED: free RAM {1} MB below {2} MB; {3} of {4} processes still running" -f (Get-Date), $free, $LimitMB, $left, $fp.Count)
    }
    Start-Sleep -Seconds $Seconds
}
