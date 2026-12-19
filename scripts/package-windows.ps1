#Requires -Version 7.2
[CmdletBinding()]
param(
    [string]$BinaryDir = "$PSScriptRoot\..\build\release",
    [string]$DistributionDir = "$PSScriptRoot\..\build\dist",
    [string]$CacheDir = "$PSScriptRoot\..\build\downloads",
    [string]$WorkDir = "$PSScriptRoot\..\build\packaging",
    [ValidatePattern('^\d+\.\d+\.\d+$')][string]$Version = '0.9.0',
    [switch]$Offline,
    [switch]$SkipTests
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
if (!$IsWindows -or ![Environment]::Is64BitProcess) { throw 'Use 64-bit PowerShell on Windows.' }
$repo = Split-Path -Parent $PSScriptRoot
$BinaryDir = [IO.Path]::GetFullPath($BinaryDir,$PWD.Path)
$DistributionDir = [IO.Path]::GetFullPath($DistributionDir,$PWD.Path)
$CacheDir = [IO.Path]::GetFullPath($CacheDir,$PWD.Path)
$WorkDir = [IO.Path]::GetFullPath($WorkDir,$PWD.Path)
$job = Join-Path $WorkDir ([guid]::NewGuid().ToString('N').Substring(0,12))
$stage = Join-Path $job 'app'
$release = Join-Path $job 'release'
$artifacts = @('ez-Setup-x64.exe','ez-Portable-x64.zip','ez-Lite-x64.zip','ez-CLI-x64.zip')
foreach ($dir in $release,"$stage\licenses",$DistributionDir) { [void][IO.Directory]::CreateDirectory($dir) }

function Write-EditionZip([string]$Edition) {
    $file = "$release\ez-$Edition-x64.zip"
    [IO.Compression.ZipFile]::CreateFromDirectory($stage,$file,[IO.Compression.CompressionLevel]::Optimal,$false)
    $zip = [IO.Compression.ZipFile]::OpenRead($file)
    try {
        foreach ($item in @('ezc.exe','templates/main.ez','templates/main.cpp','licenses/LICENSES.md')) {
            if (!$zip.GetEntry($item)) { throw "Missing $item in $Edition" }
        }
        if ([bool]$zip.GetEntry('ez-studio.exe') -ne ($Edition -ne 'CLI') -or
            [bool]$zip.GetEntry('toolchain/bin/clang++.exe') -ne ($Edition -eq 'Portable') -or
            [bool]$zip.GetEntry('toolchain.version') -ne ($Edition -eq 'Portable')) {
            throw "Unexpected payload in $Edition"
        }
    } finally { $zip.Dispose() }
}

function Get-PayloadSize([string]$Root) {
    $total = 0L
    foreach ($file in [IO.Directory]::EnumerateFiles($Root,'*','AllDirectories')) {
        $total += [IO.FileInfo]::new($file).Length
    }
    return $total
}

# Stage only named products and distributable example sources. Do not include
# a developer's build folder, IDE state, generated cases or executables.
Copy-Item -LiteralPath "$BinaryDir\ezc.exe" -Destination $stage
Copy-Item -LiteralPath "$repo\docs\LICENSES.md" -Destination "$stage\licenses"
Copy-Item -LiteralPath "$repo\docs\DISTRIBUTION.md" -Destination $stage
foreach ($subdir in 'examples','templates') {
    foreach ($file in Get-ChildItem -LiteralPath "$repo\$subdir" -Recurse -File) {
        if ($file.Extension -notin '.ez','.in','.out','.cpp','.hpp','.h','.md') { continue }
        $rel = [IO.Path]::GetRelativePath($repo,$file.FullName)
        if ($rel -match '(^|[\\/])(\.|build[\\/]|target[\\/])') { continue }
        $dest = Join-Path $stage $rel
        [void][IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($dest))
        Copy-Item -LiteralPath $file.FullName -Destination $dest
    }
}
& "$PSScriptRoot\collect-cli-licenses.ps1" -Destination "$stage\licenses\cli"
if (!(Get-ChildItem -LiteralPath "$stage\licenses\cli" -Recurse -File)) { throw 'No CLI notices' }
Write-EditionZip CLI
Copy-Item -LiteralPath "$BinaryDir\ez-studio.exe" -Destination $stage
& "$PSScriptRoot\collect-rust-licenses.ps1" -Destination "$stage\licenses\studio"
if (!(Get-ChildItem -LiteralPath "$stage\licenses\studio" -Recurse -File)) { throw 'No Studio notices' }
Write-EditionZip Lite

$nsis = & "$PSScriptRoot\get-windows-tools.ps1" -CacheDir $CacheDir -WorkDir $job -Stage $stage -Offline:$Offline
# The toolchain must resolve and link without inheriting a compiler from PATH.
$oldPath = $env:PATH
try {
    $env:PATH = "$env:SystemRoot\System32;$env:SystemRoot"
    & "$stage\toolchain\bin\clang++.exe" -std=c++20 -O2 -static "$stage\templates\main.cpp" -o "$job\probe.exe"
    if ($LASTEXITCODE -ne 0) { throw 'Bundled C++20 compiler failed' }
    $sum = '5 1 2 3 4 5' | & "$job\probe.exe"
    if ($LASTEXITCODE -ne 0 -or $sum -ne '15') { throw 'Unexpected toolchain smoke test result' }
} finally { $env:PATH = $oldPath }
Write-EditionZip Portable

# Write a fixed list of managed files into the uninstaller. Remove directories
# only after their known contents, and only if the directories are empty.
$removeList = "$job\remove.nsh"
$uninstall = [Collections.Generic.List[string]]::new()
foreach ($file in [IO.Directory]::EnumerateFiles($stage,'*','AllDirectories')) {
    $rel = [IO.Path]::GetRelativePath($stage,$file)
    if ($rel -match '["$\r\n]' -or $rel.Length -gt 110) { throw "Unsupported NSIS path: $rel" }
    $uninstall.Add('Delete "$INSTDIR\' + $rel + '"')
}
$dirs = [IO.Directory]::GetDirectories($stage,'*','AllDirectories') | Sort-Object Length -Descending
foreach ($dir in $dirs) {
    $uninstall.Add('RMDir "$INSTDIR\' + [IO.Path]::GetRelativePath($stage,$dir) + '"')
}
[IO.File]::WriteAllLines($removeList,$uninstall,[Text.UTF8Encoding]::new($true))
& $nsis /V2 /WX "/DVERSION=$Version" "/DOUTPUT=$release\ez-Setup-x64.exe" "/DSTAGE=$stage" "/DREMOVE_LIST=$removeList" "$repo\installer\ez.nsi"
if ($LASTEXITCODE -ne 0) { throw 'NSIS failed' }
$sizes = [ordered]@{ version=$Version; full_unpacked_bytes=(Get-PayloadSize $stage)
    toolchain_bytes=(Get-PayloadSize "$stage\toolchain"); packages=[ordered]@{} }
foreach ($artifact in $artifacts) {
    $sizes.packages[$artifact] = (Get-Item -LiteralPath "$release\$artifact").Length
}
$sizes | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath "$release\sizes.json" -Encoding utf8
$checksums = foreach ($artifact in $artifacts + @('sizes.json')) {
    (Get-FileHash -LiteralPath "$release\$artifact" -Algorithm SHA256).Hash.ToLowerInvariant() + "  $artifact"
}
[IO.File]::WriteAllText("$release\SHA256SUMS.txt",($checksums -join [char]10) + [char]10)
if (!$SkipTests) {
    & "$PSScriptRoot\test-editions.ps1" -DistributionDir $release -FullDir $stage -WorkDir $job
    & "$PSScriptRoot\test-installer.ps1" -DistributionDir $release -WorkDir $job
    & "$PSScriptRoot\test-distribution.ps1" -DistributionDir $release -ReportPath "$release\test-distribution.json"
}
foreach ($file in [IO.Directory]::EnumerateFiles($release)) {
    Copy-Item -LiteralPath $file -Destination $DistributionDir -Force
}
Write-Host "Packaged ez $Version. Full staging directory: $stage"
Write-Host "Distribution: $DistributionDir"
