#Requires -Version 7.2
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$DistributionDir,
    [Parameter(Mandatory)][string]$FullDir,
    [string]$WorkDir = "$PSScriptRoot\..\build\editions"
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$dist = (Resolve-Path -LiteralPath $DistributionDir).Path
$full = (Resolve-Path -LiteralPath $FullDir).Path
$work = Join-Path ([IO.Path]::GetFullPath($WorkDir,$PWD.Path)) ("도구 검사 " + [guid]::NewGuid().ToString('N').Substring(0,8))
$gcc = (Get-Command g++.exe -CommandType Application | Select-Object -First 1).Source
[void][IO.Directory]::CreateDirectory($work)
$old = $env:PATH
try {
    $env:PATH = "$(Split-Path -Parent $gcc);$env:SystemRoot\System32;$env:SystemRoot"
    $chosen = & "$full\ezc.exe" doctor --json | ConvertFrom-Json
    if ($LASTEXITCODE -ne 0 -or !$chosen.ok -or $chosen.source -ne 'bundled') { throw 'Expected bundled tool before PATH' }
    $chosen = & "$full\ezc.exe" doctor --json --cxx $gcc | ConvertFrom-Json
    if ($LASTEXITCODE -ne 0 -or !$chosen.ok -or $chosen.source -ne 'explicit' -or $chosen.path -ne $gcc) { throw 'Expected explicit GCC' }
    foreach ($edition in 'Lite','CLI') {
        $dir = Join-Path $work $edition
        [IO.Compression.ZipFile]::ExtractToDirectory("$dist\ez-$edition-x64.zip",$dir)
        $chosen = & "$dir\ezc.exe" doctor --json | ConvertFrom-Json
        if ($LASTEXITCODE -ne 0 -or !$chosen.ok -or $chosen.source -ne 'system') { throw "Expected system GCC for $edition" }
        $out = '5 1 2 3 4 5' | & "$dir\ezc.exe" run "$dir\templates\main.ez" --json --time-ms 10000 | ConvertFrom-Json
        if ($LASTEXITCODE -ne 0 -or $out.verdict -ne 'OK' -or $out.stdout.Trim() -ne '15') { throw "$edition failed" }
    }
    # Simulate an incomplete Full copy without editing any real installation.
    $path = Join-Path $work 'incomplete'
    [void][IO.Directory]::CreateDirectory("$path\toolchain\bin")
    Copy-Item -LiteralPath "$full\ezc.exe" -Destination $path
    foreach ($name in 'clang++.exe','clang-23.exe','ld.lld.exe') {
        Copy-Item -LiteralPath "$full\toolchain\bin\$name" -Destination "$path\toolchain\bin"
    }
    $bad = & "$path\ezc.exe" doctor --json | ConvertFrom-Json
    if ($LASTEXITCODE -eq 0 -or $bad.ok -or $bad.source -ne 'bundled' -or $bad.message -notmatch 'libLLVM-23.dll' -or $bad.message -notmatch 'Full') {
        throw "Incomplete Full installation went undetected. $($bad.message)"
    }
    $env:PATH = "$env:SystemRoot\System32;$env:SystemRoot"
    $bad = & "$dir\ezc.exe" doctor --json | ConvertFrom-Json
    if ($LASTEXITCODE -eq 0 -or $bad.ok -or $bad.source -ne 'none') { throw 'CLI did not report absent external compiler' }
    Write-Output 'PASS Full vs explicit vs PATH, Lite + CLI, missing LLVM DLL and missing compiler'
} finally { $env:PATH = $old }
