# Windows PowerShell 5.1 or newer, on an interactive desktop.
# From the repository root: .\benchmarks\m5_gui.ps1 -Offline -Ezc build\ezc.exe
[CmdletBinding()]
param(
    [switch]$Offline,
    [switch]$CleanPath,
    [string]$TargetDir,
    [string]$Ezc = 'build\ezc.exe',
    [ValidateRange(1, 3600)]
    [int]$TimeoutSeconds = 720,
    [switch]$WindowsMsvc,
    [string]$ProbeExecutable,
    [string]$MetricsPath
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
if ($env:OS -ne 'Windows_NT') { throw 'The Studio GUI probe requires Windows.' }

function Invoke-StudioProbe {
    param([string]$Executable, [string]$RunRoot, [switch]$Restart, [switch]$Fresh)

    # Start-Process joins ArgumentList with spaces. Quote the absolute folder explicitly.
    $arguments = @('--gui-test', ('"' + $RunRoot + '"'))
    $logName = 'steps.log'
    if ($Fresh) { $arguments += '--fresh' }
    if ($Restart) {
        $arguments += '--restart'
        $logName = 'restart.log'
        if (Test-Path -LiteralPath (Join-Path $RunRoot 'restart.csv')) {
            throw 'Refusing to reuse existing restart timings.'
        }
    }
    $log = Join-Path $RunRoot $logName
    if (Test-Path -LiteralPath $log) { throw "Refusing to overwrite $log" }
    $diagnostics = $RunRoot + '.' + $logName + '.stderr'
    if (Test-Path -LiteralPath $diagnostics) { throw "Refusing to overwrite $diagnostics" }
    $process = Start-Process -FilePath $Executable -ArgumentList $arguments -WindowStyle Normal -PassThru -RedirectStandardError $diagnostics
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
        if ($process.ExitCode -ne 0) { throw "Studio exited with $($process.ExitCode). See $log and $diagnostics" }
    } finally {
        $process.Dispose()
    }
    $last = Get-Content -LiteralPath $log -Encoding UTF8 -Tail 1
    if ($last -cnotmatch '^\d+ PASS$') { throw "Missing final PASS in $log" }
    Write-Output "$logName  $last"
}

function Test-StudioExecutable {
    param([string]$RunRoot)
    $binary = Join-Path $RunRoot 'Practice\.ez-export\solution.exe'
    if (-not (Test-Path -LiteralPath $binary -PathType Leaf)) {
        throw 'Missing Studio executable export'
    }
    $standalone = Join-Path $RunRoot 'standalone'
    $null = New-Item -ItemType Directory -Path $standalone -ErrorAction Stop
    $program = Join-Path $standalone 'solution.exe'
    Copy-Item -LiteralPath $binary -Destination $program
    $stdin = Join-Path $standalone 'sample.in'
    $stdout = Join-Path $standalone 'sample.out'
    Set-Content -LiteralPath $stdin -Encoding ASCII -Value @('5', '1 2 3 4 5')
    $process = Start-Process -FilePath $program -WorkingDirectory $standalone -WindowStyle Hidden -PassThru -RedirectStandardInput $stdin -RedirectStandardOutput $stdout
    try {
        $null = $process.Handle
        if (-not $process.WaitForExit(10000)) {
            Stop-Process -InputObject $process -Force -ErrorAction SilentlyContinue
            throw 'Exported program did not finish'
        }
        if ($process.ExitCode -ne 0) { throw "Exported program failed with $($process.ExitCode)" }
    } finally {
        $process.Dispose()
    }
    if ((Get-Content -LiteralPath $stdout -Raw).Trim() -cne '15') { throw 'Unexpected sum from exported executable' }
    Write-Output 'PASS exported executable in a separate directory'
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
    if ($MetricsPath) {
        $metrics = [ordered]@{ samples=$n; active=$active; p50_us=$p50; p95_us=$p95; max_us=$sorted[-1] }
        foreach ($busy in 'true','false') {
            $group = @($rows | Where-Object { $_.worker_active -ceq $busy } |
                ForEach-Object { [long]$_.input_to_next_frame_us } | Sort-Object)
            if ($group.Count) {
                $key = if ($busy -eq 'true') { 'active_p95_us' } else { 'idle_p95_us' }
                $metrics[$key] = $group[[int][Math]::Ceiling(0.95 * $group.Count) - 1]
            }
        }
        [IO.File]::WriteAllText($MetricsPath, ($metrics | ConvertTo-Json -Compress))
    }
    if ($n -lt 60 -or $active -eq 0 -or $p95 -gt 50000) {
        throw 'GUI gate failed. Require n >= 60, active > 0 and nearest-rank p95 <= 50000 us.'
    }
}

$repo = Split-Path -Parent $PSScriptRoot
$previousCompiler = $env:EZ_M5_EZC
$previousPath = $env:PATH
$previousBundled = $env:EZ_GUI_REQUIRE_BUNDLED
Push-Location -LiteralPath $repo
try {
    if (-not (Test-Path -LiteralPath $Ezc -PathType Leaf)) { throw "Build ezc first. Missing $Ezc" }
    $compiler = (Get-Item -LiteralPath $Ezc).FullName
    if ($ProbeExecutable) {
        $studio = (Get-Item -LiteralPath $ProbeExecutable).FullName
    } else {
        $targetBase = if ($env:CARGO_TARGET_DIR) { $env:CARGO_TARGET_DIR } else { 'target' }
        $target = if ($TargetDir) { $TargetDir } else { Join-Path $targetBase 'gui-tests' }
        $cargoArgs = @('build', '--release', '--locked', '-p', 'ez-studio', '--features', 'gui-tests',
                       '--target-dir', $target)
        if ($WindowsMsvc) {
            # Match build-release.ps1's target layout.
            $cargoArgs += @('--target', 'x86_64-pc-windows-msvc')
            $target = Join-Path $target 'x86_64-pc-windows-msvc'
        }
        if ($Offline) { $cargoArgs += '--offline' }
        & cargo @cargoArgs
        if ($LASTEXITCODE -ne 0) { throw "Cargo build failed with exit code $LASTEXITCODE" }
        $studio = (Get-Item -LiteralPath (Join-Path $target 'release\ez-studio.exe')).FullName
    }

    # The probe itself creates this directory and its isolated session on first launch.
    $runRoot = Join-Path ([IO.Path]::GetTempPath()) ('ez M8 GUI ' + [Guid]::NewGuid().ToString('N'))
    if ($runRoot.StartsWith(($repo + '\'), [StringComparison]::OrdinalIgnoreCase)) {
        throw 'Choose a TEMP directory outside the repository.'
    }
    if (Test-Path -LiteralPath $runRoot) { throw "Run folder already exists: $runRoot" }
    Write-Output "Probe files retained in $runRoot"
    $env:EZ_M5_EZC = $compiler
    if ($CleanPath) {
        $env:PATH = "$env:SystemRoot\System32;$env:SystemRoot"
        $env:EZ_GUI_REQUIRE_BUNDLED = '1'
    }
    $fresh = $runRoot + ' fresh ' + [char]0xD55C + [char]0xAE00
    Write-Output "First-run files retained in $fresh"
    Invoke-StudioProbe -Executable $studio -RunRoot $fresh -Fresh
    foreach ($image in @('first-run.png', 'dp-strategy.png', 'algorithm-plan.png', 'algorithm-compare.png', 'callback-matches.png', 'composition-graph.png')) {
        if (-not (Test-Path -LiteralPath (Join-Path $fresh $image) -PathType Leaf)) {
            throw "No rendered frame for $image"
        }
    }
    Get-Content -LiteralPath (Join-Path $fresh 'steps.log') -Encoding UTF8
    Test-StudioExecutable -RunRoot $fresh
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
    $env:PATH = $previousPath
    $env:EZ_GUI_REQUIRE_BUNDLED = $previousBundled
    $env:EZ_M5_EZC = $previousCompiler
    Pop-Location
}
