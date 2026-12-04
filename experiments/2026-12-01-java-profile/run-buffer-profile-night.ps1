param([int]$AfterProcessId = 0, [switch]$CatalogueTiming)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$name = if ($CatalogueTiming) { 'matrix-timing-night' }
        elseif ($AfterProcessId) { 'small-bin-scan-night' }
        else { 'buffer-waits-night' }
$logDir = Join-Path $root "data/flpq-all/$name"
New-Item -ItemType Directory -Path $logDir | Out-Null
$statusFile = Join-Path $logDir 'status.json'

Add-Type -TypeDefinition @'
using System.Runtime.InteropServices;
public static class BufferProfilePower {
    [DllImport("kernel32.dll")]
    public static extern uint SetThreadExecutionState(uint flags);
}
'@

$state = [ordered]@{
    started = (Get-Date).ToString('o')
    launcher_pid = $PID
    status = 'running'
}
$state | ConvertTo-Json | Set-Content -Encoding utf8 -LiteralPath $statusFile
$keepAwake = [BufferProfilePower]::SetThreadExecutionState([uint32]2147483649)
try {
    $state.awake_request = ($keepAwake -ne 0)
    $state | ConvertTo-Json | Set-Content -Encoding utf8 -LiteralPath $statusFile
    $experiment = '/mnt/d/semen_task_avtomat/experiments/2026-12-01-java-profile'
    if ($AfterProcessId) {
        $previous = Get-Process -Id $AfterProcessId -ErrorAction SilentlyContinue
        if ($previous) { $previous | Wait-Process -Timeout 14400 }
        $runner = if ($CatalogueTiming) { 'run-catalog-matrix-timing.sh' } else { 'run-small-bin-scan-night.sh' }
        & wsl.exe -d Ubuntu -- bash "$experiment/$runner" 1> (Join-Path $logDir 'run.stdout') 2> (Join-Path $logDir 'run.stderr')
        $state.exit_code = $LASTEXITCODE
        $state.status = if ($state.exit_code -eq 0) { 'passed' } else { 'failed' }
    } else {
        $lock = '/mnt/d/semen_task_avtomat/data/flpq-all/overnight-count-host-bins.lock'
        & wsl.exe -d Ubuntu -- flock -w 5400 $lock python3 "$experiment/profile-buffer-waits.py" --luindex 1> (Join-Path $logDir 'luindex.stdout') 2> (Join-Path $logDir 'luindex.stderr')
        $state.luindex_exit = $LASTEXITCODE
        $state.avrora_summary_exists = Test-Path (Join-Path $root 'data/flpq-all/avrora-buffer-waits/summary.json')
        $state.luindex_summary_exists = Test-Path (Join-Path $root 'data/flpq-all/luindex-buffer-waits/summary.json')
        $state.status = if ($state.luindex_exit -eq 0 -and $state.avrora_summary_exists -and $state.luindex_summary_exists) { 'passed' } else { 'failed' }
    }
} catch {
    $state.status = 'failed'
    $state.error = $_.Exception.Message
} finally {
    [void][BufferProfilePower]::SetThreadExecutionState([uint32]2147483648)
    $state.finished = (Get-Date).ToString('o')
    $state | ConvertTo-Json | Set-Content -Encoding utf8 -LiteralPath $statusFile
}
if ($state.status -ne 'passed') { exit 1 }
