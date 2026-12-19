#Requires -Version 7.2
[CmdletBinding()]
param(
    [string]$DistributionDir = "$PSScriptRoot\..\build\dist",
    [string]$WorkDir = "$PSScriptRoot\..\build\installer-tests",
    [string]$PreviousInstaller
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
if (!$IsWindows) { throw 'Windows required' }
$setup = (Resolve-Path -LiteralPath (Join-Path $DistributionDir 'ez-Setup-x64.exe')).Path
$portable = (Resolve-Path -LiteralPath (Join-Path $DistributionDir 'ez-Portable-x64.zip')).Path
$version = (Get-Content -Raw -LiteralPath (Join-Path $DistributionDir 'sizes.json') | ConvertFrom-Json).version
$base = [IO.Path]::GetFullPath($WorkDir,$PWD.Path)
$test = Join-Path $base ('test-' + [guid]::NewGuid().ToString('N').Substring(0,10))
$install = Join-Path $test '한글 ez'
if ($install.Length -gt 145) { throw 'Choose a shorter -WorkDir' }
if (Test-Path -LiteralPath $test) { throw 'Test path already exists' }
[void][IO.Directory]::CreateDirectory($test)
$oldTemp = $env:TEMP
$oldTmp = $env:TMP

function Invoke-SilentSetup([string]$Exe,[string]$Arguments) {
    $p = Start-Process -FilePath $Exe -ArgumentList $Arguments -WorkingDirectory $test -WindowStyle Hidden -Wait -PassThru
    if ($p.ExitCode -ne 0) { throw "Setup returned $($p.ExitCode)" }
}
function Assert-Isolated {
    $marker = Join-Path $install '.ez-studio-install'
    if (![IO.File]::Exists($marker) -or [IO.File]::ReadAllText($marker) -ne 'ez-studio-x64-1') {
        throw 'Installation missing isolated marker'
    }
}
function Test-Payload {
    $zip = [IO.Compression.ZipFile]::OpenRead($portable)
    try {
        foreach ($entry in $zip.Entries) {
            if (!$entry.Name) { continue }
            $file = [IO.FileInfo]::new((Join-Path $install $entry.FullName))
            if (!$file.Exists -or $file.Length -ne $entry.Length) { throw "Install mismatch: $($entry.FullName)" }
            if ($entry.FullName -in 'ezc.exe','ez-studio.exe','templates/main.ez','toolchain/bin/clang++.exe') {
                $stream = $entry.Open()
                try {
                    $hash = (Get-FileHash -Algorithm SHA256 -InputStream $stream).Hash
                } finally { $stream.Dispose() }
                if ((Get-FileHash -LiteralPath $file.FullName).Hash -ne $hash) {
                    throw "Installed content differs from Portable: $($entry.FullName)"
                }
            }
        }
    } finally { $zip.Dispose() }
}

try {
    $env:TEMP = $test
    $env:TMP = $test
    # Use the same isolation mode for the installer and its generated uninstaller.
    # PreviousInstaller must be a trusted ez installer supporting /ISOLATED.
    $first = if ($PreviousInstaller) { (Resolve-Path -LiteralPath $PreviousInstaller).Path } else { $setup }
    Invoke-SilentSetup $first "/S /ISOLATED /D=$install"
    Assert-Isolated
    $before = & "$install\ezc.exe" --version
    if ($LASTEXITCODE -ne 0 -or !$before) { throw 'Missing initial version' }
    if (!$PreviousInstaller) { Test-Payload }
    $sentinel = Join-Path $install '내 프로젝트\keep.ez'
    [void][IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($sentinel))
    $token = [guid]::NewGuid().ToString()
    [IO.File]::WriteAllText($sentinel,$token)
    # Damage only a managed template in this uniquely created test installation.
    $template = Join-Path $install 'templates\main.ez'
    [IO.File]::WriteAllText($template,'')
    Invoke-SilentSetup $setup "/S /ISOLATED /D=$install"
    Assert-Isolated
    $after = & "$install\ezc.exe" --version
    if ($LASTEXITCODE -ne 0 -or $after -ne "ezc $version") { throw "Unexpected version: $after" }
    if ($PreviousInstaller -and $after -eq $before) { throw 'Previous installer must be a different version' }
    Write-Host "Verified update: $before -> $after"
    Test-Payload
    if ([IO.File]::ReadAllText($sentinel) -ne $token) { throw 'Update changed user data' }
    Invoke-SilentSetup "$install\Uninstall.exe" '/S /ISOLATED'
    for ($i = 0; $i -lt 100 -and (Test-Path -LiteralPath "$install\Uninstall.exe"); $i++) {
        Start-Sleep -Milliseconds 100
    }
    if ([IO.File]::ReadAllText($sentinel) -ne $token) { throw 'Uninstall changed user data' }
    $remaining = [IO.Directory]::GetFiles($install,'*','AllDirectories')
    if ($remaining.Count -ne 1 -or $remaining[0] -ne $sentinel) { throw "Unexpected files left after uninstall: $remaining" }
    [IO.File]::Delete($sentinel)
    [IO.Directory]::Delete([IO.Path]::GetDirectoryName($sentinel))
    [IO.Directory]::Delete($install)
    Write-Host 'PASS: isolated per-user files, Unicode path, reinstall, template repair, uninstall and project preservation'
} finally {
    $env:TEMP = $oldTemp
    $env:TMP = $oldTmp
    if (![IO.Directory]::GetFileSystemEntries($test).Length) { [IO.Directory]::Delete($test) }
}
