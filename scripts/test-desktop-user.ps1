#Requires -Version 7.2
# Invoked only in the dedicated, fresh profile made by test-desktop.ps1.
[CmdletBinding()]
param([Parameter(Mandatory)][string]$ExpectedSid)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$r = [ordered]@{ format=1; checks='FAIL'; stage='identity'; gui_tested=$false; code=0 }
function Invoke-Setup([string]$Exe) {
    $p = Start-Process -FilePath $Exe -WorkingDirectory $env:TEMP -ArgumentList '/S' -WindowStyle Hidden -PassThru
    if (!$p.WaitForExit(300000) -or $p.ExitCode -ne 0) { throw 'Setup failed' }
}
function Test-Window([bool]$First) {
    $argsForStudio = @{}
    if ($First) { $argsForStudio.ArgumentList = '"' + $source + '"' }
    $watch = [Diagnostics.Stopwatch]::StartNew()
    $log = Join-Path $env:TEMP "render-$First.log"
    $env:EZ_STUDIO_RENDERER_DIAGNOSTICS = '1'
    $p = Start-Process -FilePath $app -WorkingDirectory $env:TEMP -PassThru -RedirectStandardError $log @argsForStudio
    try {
        while ($watch.Elapsed.TotalSeconds -lt 90) {
            $p.Refresh()
            if ($p.HasExited) {
                $r.code = $p.ExitCode
                throw 'Studio exited before the window was ready'
            }
            if ($p.MainWindowHandle -ne 0 -and $p.MainWindowTitle -eq 'ez Studio' -and $p.Responding) {
                $ms = $watch.ElapsedMilliseconds
                Start-Sleep -Seconds 2
                $p.Refresh()
                if (!$p.Responding -or $p.MainWindowTitle -ne 'ez Studio' -or !$p.CloseMainWindow() -or
                    !$p.WaitForExit(30000) -or $p.ExitCode -ne 0) { throw 'Window did not exit cleanly' }
                $p.WaitForExit()
                # Publish only the renderer type, without device names or log text.
                $diagnostic = [IO.File]::ReadAllText($log)
                if ($diagnostic -match '(?m)^EZ_STUDIO_RENDERER=(Dx12/[A-Za-z]+|Glow)\r?$') {
                    if ($First) { $r.renderer = $Matches[1] }
                    elseif ($r.renderer -ne $Matches[1]) { throw 'Renderer changed on restart' }
                }
                return $ms
            }
            Start-Sleep -Milliseconds 100
        }
        throw 'Timed out waiting for a responsive window'
    } finally {
        if (!$p.HasExited) { [void]$p.CloseMainWindow() }
        $p.Dispose()
    }
}
function Assert-Session {
    $state = Get-Content -LiteralPath $session -Raw | ConvertFrom-Json
    $path = $state.tabs[$state.selected].path
    if ([IO.Path]::GetFileName($path) -ne 'main.ez' -or
        [IO.Path]::GetFileName($state.root) -ne '문제 Ω') { throw 'Unexpected workspace or selected tab' }
}
try {
    $identity = [Security.Principal.WindowsIdentity]::GetCurrent()
    $r.elevated = ([Security.Principal.WindowsPrincipal]::new($identity)).IsInRole(
        [Security.Principal.WindowsBuiltInRole]::Administrator)
    $groups = @($identity.Groups | ForEach-Object { $_.Value })
    $r.admin_member = 'S-1-5-32-544' -in $groups
    if ($identity.User.Value -ne $ExpectedSid -or $r.elevated -or $r.admin_member -or
        'S-1-5-32-545' -notin $groups -or [Environment]::UserName -ne (Split-Path $PSScriptRoot -Leaf) -or
        [Environment]::UserName -cnotmatch '^eztest[a-f0-9]{10}$') { throw 'Expected standard test account' }
    $r.interactive = [Environment]::UserInteractive
    if (!$r.interactive) { throw 'Expected an interactive desktop' }
    $r.stage = 'fresh profile'
    $env:USERPROFILE = [Environment]::GetFolderPath('UserProfile')
    $env:LOCALAPPDATA = [Environment]::GetFolderPath('LocalApplicationData')
    $env:APPDATA = [Environment]::GetFolderPath('ApplicationData')
    $programs = [Environment]::GetFolderPath('Programs','Create')
    if (!$env:LOCALAPPDATA -or !$programs -or
        (Split-Path $env:USERPROFILE -Leaf) -ne [Environment]::UserName -or
        !$env:LOCALAPPDATA.StartsWith("$env:USERPROFILE\",'OrdinalIgnoreCase') -or
        !$programs.StartsWith("$env:USERPROFILE\",'OrdinalIgnoreCase')) { throw 'Missing standard profile' }
    $env:TEMP = $env:TMP = Join-Path $env:LOCALAPPDATA 'Temp'
    [void][IO.Directory]::CreateDirectory($env:TEMP)
    $env:PATH = "$env:SystemRoot\System32;$env:SystemRoot"
    $env:EZ_STUDIO_STATE = $env:CXX = $null
    $setup = "$PSScriptRoot\ez-Setup-x64.exe"
    $installed = "$env:LOCALAPPDATA\Programs\ez Studio"
    $app = "$installed\ez-studio.exe"
    $cli = "$installed\ezc.exe"
    $template = "$installed\templates\main.ez"
    $link = "$programs\ez Studio.lnk"
    $key = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\ezStudio'
    $session = "$env:LOCALAPPDATA\EZ Studio\session.json"
    foreach ($file in $installed,$link,$key,$session) {
        if (Test-Path -LiteralPath $file) { throw 'Expected a fresh profile' }
    }
    $r.fresh_profile = $true
    $r.stage = 'default installation'
    $timer = [Diagnostics.Stopwatch]::StartNew()
    Invoke-Setup $setup
    $r.install_ms = $timer.ElapsedMilliseconds
    $r.stage = 'registration'
    $reg = Get-ItemProperty -LiteralPath $key
    if ([IO.File]::ReadAllText("$installed\.ez-studio-install") -ne 'ez-studio-x64-0' -or
        $reg.InstallLocation -ne $installed -or $reg.DisplayName -ne 'ez Studio' -or
        !(Test-Path -LiteralPath $link) -or !(Test-Path -LiteralPath $app)) { throw 'Registration mismatch' }
    $r.version = $reg.DisplayVersion
    $r.default_install = $true
    $shell = New-Object -ComObject WScript.Shell
    if ($shell.CreateShortcut($link).TargetPath -ne $app) { throw 'Wrong Start menu target' }
    $r.start_menu = $true
    $r.stage = 'bundled compiler'
    $doctor = & $cli doctor --json | ConvertFrom-Json
    if ($LASTEXITCODE -or !$doctor.ok -or $doctor.source -ne 'bundled') { throw 'Bundled Clang required' }
    $folder = Join-Path $env:USERPROFILE '문제 Ω'
    $null = New-Item -ItemType Directory -Path $folder
    $source = Join-Path $folder 'main.ez'
    Copy-Item -LiteralPath $template -Destination $source
    $hash = (Get-FileHash -LiteralPath $source).Hash
    Set-Location -LiteralPath $folder
    $timer.Restart()
    $result = '5 1 2 3 4 5' | & $cli run $source --release --json | ConvertFrom-Json
    if ($LASTEXITCODE -or $result.verdict -ne 'OK' -or $result.stdout.Trim() -ne '15' -or
        $result.builds -ne 1) { throw 'Native smoke test failed' }
    $r.build_and_run_ms = $timer.ElapsedMilliseconds
    $r.system_path_only = $true
    $r.stage = 'first window'
    $r.first_window_ms = Test-Window $true
    $r.stage = 'session'
    Assert-Session
    $savedAt = [IO.File]::GetLastWriteTimeUtc($session)
    $r.stage = 'repair'
    [IO.File]::WriteAllText($template,'')
    Invoke-Setup $setup
    if ((Get-FileHash -LiteralPath $template).Hash -ne $hash) { throw 'Template repair failed' }
    $r.reinstall_repair = $true
    $r.stage = 'second window'
    $r.second_window_ms = Test-Window $false
    $r.stage = 'restored session'
    Assert-Session
    if ([IO.File]::GetLastWriteTimeUtc($session) -le $savedAt) { throw 'Session was not saved again' }
    $r.restored = $true
    $r.gui_tested = $true
    $savedHash = (Get-FileHash -LiteralPath $session).Hash
    # Use the ordinary installed compiler with a separate test-only renderer.
    # The release windows and their real session were already checked above.
    $r.stage = 'GUI regression'
    $metrics = "$PSScriptRoot\result\metrics.json"
    # Keep the original probe failure, but still check cleanup and user data.
    $probeFailure = $null
    try {
        & "$PSScriptRoot\m5_gui.ps1" -CleanPath -Ezc $cli -ProbeExecutable "$PSScriptRoot\ez-studio-probe.exe" -MetricsPath $metrics | Out-Null
        $r.edits = Get-Content -LiteralPath $metrics -Raw | ConvertFrom-Json
        if ($r.edits.samples -lt 60 -or $r.edits.active -le 0 -or $r.edits.p95_us -gt 50000) {
            throw 'Invalid GUI evidence'
        }
    } catch {
        $probeFailure = $_
    }
    $r.stage = 'uninstall'
    Invoke-Setup "$installed\Uninstall.exe"
    for ($i=0; $i -lt 300 -and (Test-Path -LiteralPath $installed); $i++) { Start-Sleep -Milliseconds 100 }
    foreach ($file in $installed,$link,$key) {
        if (Test-Path -LiteralPath $file) { throw 'Uninstall left managed data behind' }
    }
    if ((Get-FileHash -LiteralPath $source).Hash -ne $hash -or
        (Get-FileHash -LiteralPath $session).Hash -ne $savedHash) { throw 'User files changed' }
    $r.uninstall_preserved_project = $true
    $r.uninstall_preserved_session = $true
    if ($probeFailure) {
        $r.stage = 'GUI regression'
        throw $probeFailure
    }
    $r.stage = 'finished'
    $r.checks = 'PASS'
} catch {
    $r.line = $_.InvocationInfo.ScriptLineNumber
    $r.error_type = $_.Exception.GetType().Name
    if ($r.stage -eq 'GUI regression') {
        if (Test-Path -LiteralPath $metrics) {
            $r.edits = Get-Content -LiteralPath $metrics -Raw | ConvertFrom-Json
            $r.code = $r.edits.p95_us
            $r.stage = 'GUI p95 in microseconds'
        } else {
            # Report phase and verdict, never a workspace path, process log or sample.
            $steps = Get-ChildItem -LiteralPath $env:TEMP -Directory -Filter 'ez M8 GUI *' |
                ForEach-Object { Get-ChildItem -LiteralPath $_.FullName -Filter '*.log' } |
                Sort-Object -Property LastWriteTime -Descending | Select-Object -First 1
            if ($steps -and [IO.File]::ReadAllText($steps.FullName) -cmatch '(?m)^(\d+) expected ([A-Z_]+), saw ([A-Z_]*)') {
                $r.stage = "GUI phase $($Matches[1]) expected $($Matches[2]) got $($Matches[3])"
            }
            foreach ($log in Get-ChildItem -LiteralPath $env:TEMP -Filter 'ez M8 GUI *.stderr' -File) {
                if ([IO.File]::ReadAllText($log.FullName) -match 'probe\.rs:(\d+)') {
                    $r.code = [int]$Matches[1]
                    $r.stage += ' at Rust line'
                }
            }
        }
    }
} finally {
    [IO.File]::WriteAllText("$PSScriptRoot\result\check.json",($r | ConvertTo-Json -Compress))
}
if ($r.checks -ne 'PASS') { exit 1 }
