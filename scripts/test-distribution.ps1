#Requires -Version 7.2
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$DistributionDir,
    [string]$ReportPath,
    [string]$WorkDir = "$PSScriptRoot\..\build\distribution-tests",
    [switch]$Headless
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
if (!$IsWindows) { throw 'Windows required' }
$dist = (Resolve-Path -LiteralPath $DistributionDir).Path
$root = Join-Path ([IO.Path]::GetFullPath($WorkDir,$PWD.Path)) ('ez-' + [Guid]::NewGuid().ToString('N').Substring(0,8))
$installed = Join-Path $root '설치 폴더 Ω'
$portable = Join-Path $root '이동식 폴더 Ω'
$setup = Join-Path $dist 'ez-Setup-x64.exe'
if ($installed.Length -gt 145 -or (Test-Path -LiteralPath $root)) { throw 'Use a short, fresh workspace.' }
[void][IO.Directory]::CreateDirectory($root)
$report = [ordered]@{ format = 1; system_path_only = $true; clean_vm = $false; network_blocked = $false
    elevated = ([Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent())).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
    installer_bytes = (Get-Item -LiteralPath $setup).Length
    portable_bytes = (Get-Item -LiteralPath "$dist\ez-Portable-x64.zip").Length }
function Invoke-PackageProcess([string]$Executable, [string[]]$Arguments, [string]$InputText = '', [int]$ExpectedExit = 0) {
    $p = [Diagnostics.Process]::new()
    $p.StartInfo = [Diagnostics.ProcessStartInfo]::new($Executable)
    $p.StartInfo.UseShellExecute = $false
    $p.StartInfo.CreateNoWindow = $true
    $p.StartInfo.WorkingDirectory = $root
    $p.StartInfo.RedirectStandardInput = $true
    $p.StartInfo.RedirectStandardOutput = $true
    $p.StartInfo.RedirectStandardError = $true
    $p.StartInfo.StandardOutputEncoding = [Text.UTF8Encoding]::new($false)
    $p.StartInfo.StandardErrorEncoding = [Text.UTF8Encoding]::new($false)
    $p.StartInfo.StandardInputEncoding = [Text.UTF8Encoding]::new($false)
    foreach ($arg in $Arguments) { $p.StartInfo.ArgumentList.Add($arg) }
    try {
        [void]$p.Start()
        $stdout = $p.StandardOutput.ReadToEndAsync()
        $stderr = $p.StandardError.ReadToEndAsync()
        $p.StandardInput.Write($InputText)
        $p.StandardInput.Close()
        if (!$p.WaitForExit(180000)) { $p.Kill($true); throw "Timeout $Executable" }
        if ($p.ExitCode -ne $ExpectedExit) {
            throw "Unexpected exit $($p.ExitCode) for $Arguments $($stdout.Result) $($stderr.Result)"
        }
        return $stdout.Result
    } finally { $p.Dispose() }
}
function Invoke-PackageJob([string[]]$Options, [string]$InputText = '', [string]$Verdict = 'OK') {
    # This is a packaging check. Fresh binaries may wait for Windows to
    # scan them. The runner suite separately tests exact time limits.
    if ($Options[0] -ne 'build' -and $Options -notcontains '--time-ms') {
        $Options += @('--time-ms','10000')
    }
    $exit = if ($Verdict -eq 'WA') { 1 } else { 0 }
    $out = Invoke-PackageProcess $ezc ($Options + @('--json')) $InputText $exit | ConvertFrom-Json
    if ($out.verdict -ne $Verdict) { throw "Unexpected $($out.verdict) for $Options" }
    return $out
}
function Test-SampleOutput([string]$Path, [string]$Values, [string]$Expected) {
    $out = Invoke-PackageJob @('run',$Path,'--time-ms','10000') $Values
    if ($out.stdout.Trim() -cne $Expected) { throw "Wrong output for $Path" }
    return $out
}
function Get-TreeBytes([string]$Path) {
    [long]$total = 0
    foreach ($file in [IO.Directory]::EnumerateFiles($Path,'*','AllDirectories')) {
        $total += [IO.FileInfo]::new($file).Length
    }
    return $total
}
function Test-InstalledWindow([string]$HomeDir) {
    $timer = [Diagnostics.Stopwatch]::StartNew()
    $app = Start-Process -FilePath "$HomeDir\ez-studio.exe" -WorkingDirectory $root -WindowStyle Hidden -PassThru
    try {
        while ($timer.ElapsedMilliseconds -lt 45000) {
            $app.Refresh()
            if ($app.HasExited) { throw "Studio exited unexpectedly ($($app.ExitCode))" }
            # The renderer can briefly create an untitled helper window.
            # Only the Studio viewport accepts a close event that saves the session.
            if ($app.MainWindowHandle -ne 0 -and $app.MainWindowTitle -eq 'ez Studio' -and $app.Responding) {
                $elapsed = $timer.ElapsedMilliseconds
                [void]$app.WaitForInputIdle(5000)
                Start-Sleep -Milliseconds 500
                $app.Refresh()
                if ($app.MainWindowTitle -ne 'ez Studio' -or !$app.CloseMainWindow() -or !$app.WaitForExit(15000) -or $app.ExitCode -ne 0) {
                    throw 'Studio failed to close cleanly'
                }
                if (![IO.File]::Exists($env:EZ_STUDIO_STATE)) { throw 'Studio did not save the initial session' }
                return $elapsed
            }
            Start-Sleep -Milliseconds 25
        }
        throw 'Studio did not create a responding window'
    } finally {
        if (!$app.HasExited) {
            [void]$app.CloseMainWindow()
            if (!$app.WaitForExit(5000)) { $app.Kill($true) }
        }
        $app.Dispose()
    }
}
function Invoke-IsolatedSetup {
    $process = Start-Process -FilePath $setup -ArgumentList "/S /ISOLATED /D=$installed" -WorkingDirectory $root -WindowStyle Hidden -PassThru -Wait
    if ($process.ExitCode -ne 0 -or [IO.File]::ReadAllText("$installed\.ez-studio-install") -ne 'ez-studio-x64-1') {
        throw 'Isolated installation failed'
    }
}
$old = @{}
foreach ($key in 'PATH','TEMP','TMP','EZ_STUDIO_STATE','EZ_M5_EZC','CXX','CC','LIB','INCLUDE','CPATH','CPLUS_INCLUDE_PATH','LIBRARY_PATH','GCC_EXEC_PREFIX','COMPILER_PATH','RUSTC','PYTHONPATH','CARGO_HOME','RUSTUP_HOME','CLANG_CONFIG_FILE_SYSTEM_DIR','CLANG_CONFIG_FILE_USER_DIR') {
    $old[$key] = [Environment]::GetEnvironmentVariable($key,'Process')
    [Environment]::SetEnvironmentVariable($key,$null,'Process')
}
try {
    $env:PATH = "$env:SystemRoot\System32;$env:SystemRoot"
    $env:TMP = $env:TEMP = $root
    $env:EZ_STUDIO_STATE = Join-Path $root '개인 설정\session.json'
    if ($Headless) {
        # No desktop or graphics API is assumed on the installation runner.
        # This proves preservation of a file, not a Studio save/restore cycle.
        [void][IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($env:EZ_STUDIO_STATE))
        [IO.File]::WriteAllText($env:EZ_STUDIO_STATE,'{"probe":"preserve me"}')
        $markerHash = (Get-FileHash -LiteralPath $env:EZ_STUDIO_STATE).Hash
        $report.gui_tested = $false
        $report.first_window_ms = $null
        $report.portable_window_ms = $null
        $report.session_probe = 'marker'
    }
    Invoke-IsolatedSetup
    $report.installed_bytes = Get-TreeBytes $installed
    $report.toolchain_bytes = Get-TreeBytes "$installed\toolchain"
    if (!$Headless) { $report.first_window_ms = Test-InstalledWindow $installed }
    $ezc = Join-Path $installed 'ezc.exe'
    $cases = Join-Path $installed 'examples'
    $sample = "5`n1 2 3 4 5`n"
    $report.compile_ms = @(foreach ($n in 1..3) {
        $timer = [Diagnostics.Stopwatch]::StartNew()
        $result = Invoke-PackageJob @('build',"$installed\templates\main.ez",'-o',"$root\독립 실행.exe")
        if ($result.builds -ne 1) { throw 'Missing native build' }
        $timer.ElapsedMilliseconds
    })
    if ((Invoke-PackageProcess "$root\독립 실행.exe" @() $sample).Trim() -ne '15') { throw 'Standalone EXE failed' }
    $report.ezc_version = (Invoke-PackageProcess $ezc @('--version')).Trim()
    $doctor = Invoke-PackageProcess $ezc @('doctor','--json') | ConvertFrom-Json
    if (!$doctor.ok -or $doctor.source -ne 'bundled') { throw 'Unexpected toolchain' }
    $report.compiler = $doctor.version
    $run = Test-SampleOutput "$installed\templates\main.ez" $sample '15'
    $report.execution_us = $run.wall_us
    $report.peak_bytes = $run.peak_bytes
    $null = Test-SampleOutput "$installed\templates\main.cpp" $sample '15'
    $null = Test-SampleOutput "$cases\m4\mixed.ez" '4 3 9 1 3 6' '2'
    $null = Test-SampleOutput "$cases\m4\dsu.ez" '3 2 0 -2 -1 1 -2 -1' '1 2 -2'
    foreach ($tree in 'fenwick','segtree') {
        $null = Test-SampleOutput "$cases\m4\$tree.ez" '3 1 1 2 3 2 -2 1' '6'
    }
    $demo = "$cases\stress_demo"
    $result = Invoke-PackageJob @('verify',"$demo\buggy.ez",'--against',"$demo\oracle.cpp",'--schema',"$demo\arrays.ez",'--input',"$demo\negative.in",'--shrink','array','--out',"$root\failure") '' 'WA'
    if ((Get-Content -LiteralPath "$root\failure\reduced.in" -Raw).Trim() -ne '1 -1') { throw 'Shrink failed' }
    $null = Invoke-PackageJob @('replay',"$cases\kadane.ez",'--against',"$demo\oracle.cpp",'--case',"$root\failure") '' 'AC'
    $null = Invoke-PackageJob @('stress',"$cases\kadane.ez",'--against',"$demo\oracle.cpp",'--schema',"$demo\arrays.ez",'--seed','32','--trials','6') '' 'AC'
    $trace = Invoke-PackageJob @('trace',"$cases\m6\prefix.ez",'--input',"$cases\m6\rejoin.in")
    if (!$trace.trace.complete -or $trace.stdout.Trim() -ne '3') { throw 'Incomplete trace' }
    $contract = Invoke-PackageProcess $ezc @('check',"$cases\m6\prefix.ez",'--contracts') | ConvertFrom-Json
    if (!$contract.contracts.Count) { throw 'Missing contracts' }
    $cost = Invoke-PackageJob @('profile',"$cases\m8\rows.ez",'--input',"$cases\m8\rows.in")
    if ($cost.profile.dp[0].selected -ne 'rolling' -or $cost.stdout.Trim() -ne '6') { throw 'M8 failed' }
    $null = Invoke-PackageJob @('interact',"$cases\m7\lost.ez",'--protocol','cf1167b','--record',"$root\game.record",'--idle-ms','5000','--time-ms','10000') '' 'AC'
    $null = Invoke-PackageJob @('interact',"$cases\m7\lost.cpp",'--replay',"$root\game.record",'--idle-ms','5000','--time-ms','10000') '' 'AC'
    $null = Invoke-PackageProcess $ezc @('export',"$cases\m8\lis.ez",'--release','--target','cpp','-o',"$root\제출.cpp")
    $null = Test-SampleOutput "$root\제출.cpp" '7 3 1 2 2 5 4 6' '4'
    [IO.Compression.ZipFile]::ExtractToDirectory("$dist\ez-Portable-x64.zip",$portable)
    $ezc = Join-Path $portable 'ezc.exe'
    $null = Test-SampleOutput "$portable\templates\main.cpp" $sample '15'
    $null = Test-SampleOutput "$portable\templates\main.ez" $sample '15'
    if (!$Headless) { $report.portable_window_ms = Test-InstalledWindow $portable }
    $session = (Get-FileHash -LiteralPath $env:EZ_STUDIO_STATE).Hash
    if ($Headless -and $session -ne $markerHash) { throw 'Session marker changed before update' }
    Invoke-IsolatedSetup
    if ((Get-FileHash -LiteralPath $env:EZ_STUDIO_STATE).Hash -ne $session) { throw 'Session changed during update' }
    $process = Start-Process -FilePath "$installed\Uninstall.exe" -ArgumentList '/S /ISOLATED' -WindowStyle Hidden -Wait -PassThru
    if ($process.ExitCode -ne 0 -or [IO.File]::Exists("$installed\ezc.exe") -or (Get-FileHash -LiteralPath $env:EZ_STUDIO_STATE).Hash -ne $session) { throw 'Uninstall failed' }
    $report.checks = 'PASS'
    $data = $report | ConvertTo-Json -Depth 4
    if ($ReportPath) { [IO.File]::WriteAllText([IO.Path]::GetFullPath($ReportPath,$PWD.Path),$data + "`n") }
    Write-Output $data
} finally {
    foreach ($key in $old.Keys) { [Environment]::SetEnvironmentVariable($key,$old[$key],'Process') }
}
