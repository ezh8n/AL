#Requires -Version 7.2
# Consume an existing workflow artifact. No source build, tool installation,
# elevation request, system configuration or interactive desktop is required.
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$DistributionDir,
    [Parameter(Mandatory)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$ExpectedManifestSha256,
    [Parameter(Mandatory)][string]$WorkDir,
    [Parameter(Mandatory)][string]$ReportPath
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
if (!$IsWindows -or ![Environment]::Is64BitProcess) { throw 'Use Windows x64 PowerShell.' }

function Get-ReleaseInventory([string]$Directory, [string]$Expected) {
    $names = @('ez-Setup-x64.exe','ez-Portable-x64.zip','ez-Lite-x64.zip','ez-CLI-x64.zip')
    $manifest = Join-Path $Directory 'SHA256SUMS.txt'
    $actual = (Get-FileHash -LiteralPath $manifest -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($actual -ne $Expected) { throw 'Manifest differs from the package job output' }
    $allowed = $names + @('sizes.json')
    $hashes = [ordered]@{}
    foreach ($line in [IO.File]::ReadAllLines($manifest)) {
        if ($line -cnotmatch '^([0-9a-f]{64})  (.+)$') { throw 'Malformed manifest row' }
        $name = $Matches[2]
        if ($name -cnotin $allowed -or $hashes.Contains($name)) { throw 'Unexpected or duplicate file' }
        $hashes[$name] = $Matches[1]
    }
    if ($hashes.Count -ne $allowed.Count) { throw 'Incomplete manifest' }
    foreach ($name in $allowed) {
        $file = Join-Path $Directory $name
        if ((Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash -ne $hashes[$name]) {
            throw "Transferred file differs from manifest: $name"
        }
    }
    $sizes = Get-Content -LiteralPath "$Directory\sizes.json" -Raw | ConvertFrom-Json -AsHashtable
    if ($sizes.packages.Count -ne 4 -or $sizes.version -notmatch '^\d+\.\d+\.\d+$') {
        throw 'Invalid package inventory'
    }
    foreach ($name in $names) {
        $bytes = (Get-Item -LiteralPath (Join-Path $Directory $name)).Length
        if ($bytes -le 0 -or $bytes -ne $sizes.packages[$name]) { throw "Size mismatch: $name" }
    }
    return [ordered]@{
        manifest_sha256 = $actual
        sha256 = $hashes
        bytes = $sizes.packages
        version = $sizes.version
        toolchain_bytes = $sizes.toolchain_bytes
    }
}

function Get-RunnerEvidence {
    # Select only generic platform information. Never serialize a CIM instance,
    # machine name, hardware identifier, user identity or local path.
    $computer = Get-CimInstance -ClassName Win32_ComputerSystem -Property Model,HypervisorPresent
    $os = Get-CimInstance -ClassName Win32_OperatingSystem -Property Caption,Version,OSArchitecture
    $model = $computer.Model.Trim()
    if (!$model -or $null -eq $computer.HypervisorPresent) { throw 'Missing virtualization metadata' }
    foreach ($field in $model,$os.Caption,$os.Version,$os.OSArchitecture) {
        if (!$field -or $field -match '[\\/:\r\n]') { throw 'Unexpected OS or model text' }
    }
    return [ordered]@{
        github_hosted = ($env:GITHUB_ACTIONS -eq 'true' -and $env:EZ_RUNNER_ENVIRONMENT -eq 'github-hosted')
        install_job = ($env:GITHUB_JOB -eq 'install')
        model = $model
        hypervisor_present = [bool]$computer.HypervisorPresent
        os = $os.Caption.Trim()
        os_version = $os.Version
        architecture = $os.OSArchitecture
        elevated = ([Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent())).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
    }
}

$dist = (Resolve-Path -LiteralPath $DistributionDir).Path
$inventory = Get-ReleaseInventory $dist $ExpectedManifestSha256
$runner = Get-RunnerEvidence
$root = Join-Path ([IO.Path]::GetFullPath($WorkDir,$PWD.Path)) ('ez-vm-' + [guid]::NewGuid().ToString('N').Substring(0,8))
if (Test-Path -LiteralPath $root) { throw 'Expected a fresh test directory' }
[void][IO.Directory]::CreateDirectory($root)

# First check installation against the Portable payload, template repair,
# uninstallation and user project preservation. Then install afresh for native
# builds with a system-only PATH and a synthetic session marker.
& "$PSScriptRoot\test-installer.ps1" -DistributionDir $dist -WorkDir $root
$nativePath = Join-Path $root 'native.json'
& "$PSScriptRoot\test-distribution.ps1" -DistributionDir $dist -WorkDir $root -ReportPath $nativePath -Headless | Out-Null
$native = Get-Content -LiteralPath $nativePath -Raw | ConvertFrom-Json
if ($native.checks -ne 'PASS' -or !$native.system_path_only -or $native.gui_tested -or
    $native.session_probe -ne 'marker' -or $native.elevated -ne $runner.elevated -or
    $native.installer_bytes -ne $inventory.bytes['ez-Setup-x64.exe'] -or
    $native.portable_bytes -ne $inventory.bytes['ez-Portable-x64.zip'] -or
    $native.toolchain_bytes -ne $inventory.toolchain_bytes -or
    $native.ezc_version -ne "ezc $($inventory.version)" -or $native.compile_ms.Count -ne 3) {
    throw 'Native results do not match the transferred packages or expected test mode'
}
if ($native.compiler -notmatch '^clang version (\d+\.\d+\.\d+)\b') { throw 'Expected bundled Clang' }
$report = [ordered]@{
    format = 1
    checks = 'PASS'
    runner = $runner
    distribution = $inventory
    isolated_install = $true
    reinstall_repair = $true
    uninstall_preserved_project = $true
    session_marker_preserved = $true
    system_path_only = $native.system_path_only
    clean_vm = $native.clean_vm
    network_blocked = $native.network_blocked
    gui_tested = $native.gui_tested
    bundled_clang_version = $Matches[1]
    installed_bytes = $native.installed_bytes
    compile_ms = $native.compile_ms
    execution_us = $native.execution_us
    peak_bytes = $native.peak_bytes
}
$json = $report | ConvertTo-Json -Depth 6 -Compress
$out = [IO.Path]::GetFullPath($ReportPath,$PWD.Path)
[void][IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($out))
[IO.File]::WriteAllText($out, $json + [char]10)
Write-Output "EZ_VM_REPORT=$json"
