#Requires -Version 7.2
[CmdletBinding()]
param(
    [string]$BinaryDir = "$PSScriptRoot\..\build\release",
    [string]$DistributionDir = "$PSScriptRoot\..\build\dist",
    [string]$CacheDir = "$PSScriptRoot\..\build\downloads",
    [string]$WorkDir = "$PSScriptRoot\..\build\packaging",
    [string]$CargoTargetDir = "$PSScriptRoot\..\build\cargo-release",
    [string]$MingwBin,
    [switch]$Offline,
    [switch]$SkipTests
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
if (!$IsWindows -or ![Environment]::Is64BitProcess) { throw 'Use 64-bit PowerShell on Windows.' }
$repo = Split-Path -Parent $PSScriptRoot
$BinaryDir = [IO.Path]::GetFullPath($BinaryDir,$PWD.Path)
$CargoTargetDir = [IO.Path]::GetFullPath($CargoTargetDir,$PWD.Path)
[void][IO.Directory]::CreateDirectory($BinaryDir)
$oldPath = $env:PATH
$oldFlags = $env:RUSTFLAGS
$oldEncoded = $env:CARGO_ENCODED_RUSTFLAGS
try {
    if (!$MingwBin) {
        foreach ($bin in @('C:\msys64\mingw64\bin','C:\msys64\ucrt64\bin')) {
            if (Test-Path -LiteralPath "$bin\g++.exe") { $MingwBin = $bin; break }
        }
    }
    if ($MingwBin) { $env:PATH = (Resolve-Path -LiteralPath $MingwBin).Path + ';' + $oldPath }
    $gcc = if ($MingwBin) {
        (Resolve-Path -LiteralPath (Join-Path $MingwBin 'g++.exe')).Path
    } else {
        (Get-Command 'g++.exe' -CommandType Application | Select-Object -First 1).Source
    }
    $windres = Join-Path ([IO.Path]::GetDirectoryName($gcc)) 'windres.exe'
    $target = & $gcc -dumpmachine
    if ($LASTEXITCODE -ne 0 -or $target -ne 'x86_64-w64-mingw32') { throw 'Use a Windows x64 MinGW-w64 compiler.' }
    $obj = "$BinaryDir\ezc-res.o"
    Push-Location $repo
    try {
        & $windres -I compiler compiler/ezc.rc -O coff -o $obj
        if ($LASTEXITCODE -ne 0) { throw 'ezc resource build failed' }
        & $gcc -std=c++20 -O2 -static -pthread -s compiler/ezc.cpp $obj -o "$BinaryDir\ezc.exe"
        if ($LASTEXITCODE -ne 0) { throw 'ezc build failed' }
        $env:CARGO_ENCODED_RUSTFLAGS = $null
        $env:RUSTFLAGS = '-C target-feature=+crt-static'
        $rustTarget = 'x86_64-pc-windows-msvc'
        # Resolve the complete target inventory before collecting license
        # texts offline, including dependencies not built in this profile.
        if (!$Offline) {
            & cargo fetch --locked --target $rustTarget
            if ($LASTEXITCODE -ne 0) { throw 'Windows Cargo dependency fetch failed' }
        }
        $cargoArgs = @('build','--release','--locked','--target',$rustTarget,
                       '--target-dir',$CargoTargetDir,'-p','ez-studio')
        if ($Offline) { $cargoArgs += '--offline' }
        & cargo @cargoArgs
        if ($LASTEXITCODE -ne 0) { throw 'ez Studio build failed' }
        Copy-Item -LiteralPath "$CargoTargetDir\$rustTarget\release\ez-studio.exe" -Destination $BinaryDir -Force
    } finally { Pop-Location }
    & "$PSScriptRoot\package-windows.ps1" -BinaryDir $BinaryDir -DistributionDir $DistributionDir -CacheDir $CacheDir -WorkDir $WorkDir -Offline:$Offline -SkipTests:$SkipTests
} finally {
    $env:PATH = $oldPath
    $env:RUSTFLAGS = $oldFlags
    $env:CARGO_ENCODED_RUSTFLAGS = $oldEncoded
}
