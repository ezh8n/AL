# Windows PowerShell 5.1 or newer, on an interactive desktop.
# From the repository root: .\benchmarks\m5_gui.ps1 -Offline -Ezc build\ezc.exe
[CmdletBinding()]
param(
    [switch]$Offline,
    [string]$TargetDir,
    [string]$Ezc = 'build\ezc.exe',
    [ValidateRange(1, 3600)]
    [int]$TimeoutSeconds = 240
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
if ($env:OS -ne 'Windows_NT') { throw 'The Studio GUI probe requires Windows.' }

function Invoke-StudioProbe {
    param([string]$Executable, [string]$RunRoot, [switch]$Restart)

    # Start-Process joins ArgumentList with spaces. Quote the absolute folder explicitly.
    $arguments = @('--gui-test', ('"' + $RunRoot + '"'))
    $logName = 'steps.log'
    if ($Restart) {
        $arguments += '--restart'
        $logName = 'restart.log'
        if (Test-Path -LiteralPath (Join-Path $RunRoot 'restart.csv')) {
            throw 'Refusing to reuse existing restart timings.'
        }
    }
    $log = Join-Path $RunRoot $logName
    if (Test-Path -LiteralPath $log) { throw "Refusing to overwrite $log" }
    $process = Start-Process -FilePath $Executable -ArgumentList $arguments -WindowStyle Normal -PassThru
    try {
        # Keep a process handle open for ExitCode on Windows PowerShell.
        $null = $process.Handle
        if (-not $process.WaitForExit($TimeoutSeconds * 1000)) {
            $null = $process.CloseMainWindow()
            if (-not $process.WaitForExit(5000)) {
                Stop-Process -InputObject $process -Force -ErrorAction SilentlyContinue
            }
            throw "Studio timed out after $TimeoutSeconds seconds. See $log"
        }
        if ($process.ExitCode -ne 0) { throw "Studio exited with $($process.ExitCode). See $log" }
    } finally {
        $process.Dispose()
    }
    $last = Get-Content -LiteralPath $log -Encoding UTF8 -Tail 1
    if ($last -cnotmatch '^\d+ PASS$') { throw "Missing final PASS in $log" }
    Write-Output "$logName  $last"
}

function Show-StudioTimings {
    param([string]$Csv)
    $rows = @(Import-Csv -LiteralPath $Csv -Encoding UTF8)
    $active = 0
    $times = foreach ($row in $rows) {
        if ($row.input_to_next_frame_us -cnotmatch '^[0-9]+$' -or
            $row.worker_active -cnotin @('true', 'false')) {
            throw "Invalid timing row in $Csv"
        }
        if ($row.worker_active -ceq 'true') { $active++ }
        [long]$row.input_to_next_frame_us
    }
    $n = $rows.Count
    if ($n -eq 0) { throw "No edit timings in $Csv" }
    $sorted = @($times | Sort-Object)
    # Nearest rank over every edited frame, including edits with an active worker.
    $p50 = $sorted[[int][Math]::Ceiling(0.50 * $n) - 1]
    $p95 = $sorted[[int][Math]::Ceiling(0.95 * $n) - 1]
    Write-Output "input_to_next_frame_us n=$n active=$active p50=$p50 p95=$p95 max=$($sorted[-1])"
    if ($n -lt 60 -or $active -eq 0 -or $p95 -gt 50000) {
        throw 'GUI gate failed. Require n >= 60, active > 0 and nearest-rank p95 <= 50000 us.'
    }
}

$repo = Split-Path -Parent $PSScriptRoot
$previousCompiler = $env:EZ_M5_EZC
Push-Location -LiteralPath $repo
try {
    if (-not (Test-Path -LiteralPath $Ezc -PathType Leaf)) { throw "Build ezc first. Missing $Ezc" }
    $compiler = (Get-Item -LiteralPath $Ezc).FullName
    $targetBase = if ($env:CARGO_TARGET_DIR) { $env:CARGO_TARGET_DIR } else { 'target' }
    $target = if ($TargetDir) { $TargetDir } else { Join-Path $targetBase 'gui-tests' }
    $cargoArgs = @('build', '--release', '--locked', '-p', 'ez-studio', '--features', 'gui-tests',
                   '--target-dir', $target)
    if ($Offline) { $cargoArgs += '--offline' }
    & cargo @cargoArgs
    if ($LASTEXITCODE -ne 0) { throw "Cargo build failed with exit code $LASTEXITCODE" }
    $studio = (Get-Item -LiteralPath (Join-Path $target 'release\ez-studio.exe')).FullName

    # The probe itself creates this directory and its isolated session on first launch.
    $runRoot = Join-Path ([IO.Path]::GetTempPath()) ('ez M7 GUI ' + [Guid]::NewGuid().ToString('N'))
    if ($runRoot.StartsWith(($repo + '\'), [StringComparison]::OrdinalIgnoreCase)) {
        throw 'Choose a TEMP directory outside the repository.'
    }
    if (Test-Path -LiteralPath $runRoot) { throw "Run folder already exists: $runRoot" }
    Write-Output "Probe files retained in $runRoot"
    $env:EZ_M5_EZC = $compiler
    Invoke-StudioProbe -Executable $studio -RunRoot $runRoot
    foreach ($image in @('comparison.png', 'complexity.png', 'interactive.png')) {
        if (-not (Test-Path -LiteralPath (Join-Path $runRoot $image) -PathType Leaf)) {
            throw "No rendered frame for $image"
        }
    }
    Invoke-StudioProbe -Executable $studio -RunRoot $runRoot -Restart
    Show-StudioTimings -Csv (Join-Path $runRoot 'frames.csv')
    Write-Output 'PASS Studio GUI, session restart and edit timing gate'
} finally {
    $env:EZ_M5_EZC = $previousCompiler
    Pop-Location
}
