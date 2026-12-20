#Requires -Version 7.2
[CmdletBinding()]
param([Parameter(Mandatory)][string]$CacheDir,
      [Parameter(Mandatory)][string]$WorkDir,
      [Parameter(Mandatory)][string]$Stage,
      [switch]$Offline)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$archive = 'llvm-mingw-20261215-ucrt-x86_64'
$mingw = '6bbf64ca2c67b4571e8bd46024f6cdfe2f9c4875'
$source = "mingw-w64-$mingw.tar.gz"
$notices = Join-Path $Stage 'licenses\toolchain'
$toolchain = Join-Path $Stage 'toolchain'
foreach ($path in $CacheDir,$notices,$toolchain) {
    [void][IO.Directory]::CreateDirectory($path)
}

function Get-PinnedArchive([string]$Name, [string]$Url, [string]$Hash) {
    $path = Join-Path $CacheDir $Name
    if (!(Test-Path -LiteralPath $path -PathType Leaf)) {
        if ($Offline) { throw "Missing offline dependency: $Name" }
        $part = Join-Path $CacheDir ([guid]::NewGuid().ToString() + '.partial')
        try {
            & "$env:SystemRoot\System32\curl.exe" --fail --silent --show-error --location --proto '=https' --proto-redir '=https' --retry 3 --connect-timeout 30 --max-time 1200 --output $part $Url
            if ($LASTEXITCODE -ne 0) { throw "Download failed: $Url" }
            if ((Get-FileHash -LiteralPath $part -Algorithm SHA256).Hash -ne $Hash) {
                throw "SHA-256 mismatch for $Name"
            }
            [IO.File]::Move($part,$path)
        } finally {
            if (Test-Path -LiteralPath $part) { Remove-Item -LiteralPath $part -Force }
        }
    }
    if ((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash -ne $Hash) {
        throw "SHA-256 mismatch in cache: $Name. Reacquire from $Url"
    }
    return $path
}

$llvm = Get-PinnedArchive "$archive.zip" "https://github.com/mstorsjo/llvm-mingw/releases/download/20261215/$archive.zip" '3a8a99a53ba23f48e8f9c41214e3170a97aeb1b0b7d9dd2eb4e2c514669a2797'
$nsis = Get-PinnedArchive 'nsis.zip' 'https://downloads.sourceforge.net/project/nsis/NSIS%203/3.11/nsis-3.11.zip' 'c7d27f780ddb6cffb4730138cd1591e841f4b7edb155856901cdf5f214394fa1'
$src = Get-PinnedArchive $source "https://codeload.github.com/mingw-w64/mingw-w64/tar.gz/$mingw" '923B77197FC91A1E16EAC5130D64FB205AF626BC55E469B0038CFCA4B7662E04'
$wrapper = Get-PinnedArchive 'llvm-mingw-20261215.tar.gz' 'https://codeload.github.com/mstorsjo/llvm-mingw/tar.gz/refs/tags/20261215' 'CBDCA5D38CE3538351244668EDE36B9000F3A09B8B38C51A17840C813DB4DD1C'
# Keep the exact text from https://www.gnu.org/licenses/old-licenses/lgpl-2.1.txt
# with the installer so packaging does not depend on that host being online.
$lgpl = Join-Path $PSScriptRoot '..\installer\LGPL-2.1.txt'
if ((Get-FileHash -LiteralPath $lgpl -Algorithm SHA256).Hash -ne '20E50FE7AAE3E56378EBF0417D9DE904F55A0E61E4DF315333E632A4D3555D95') {
    throw 'LGPL-2.1.txt does not match the pinned distribution notice'
}
foreach ($path in $src,$wrapper,$lgpl) { Copy-Item -LiteralPath $path -Destination $notices }
$licenses = @{
    'clang' = 'EBCD9BBF783A73D05C53BA4D586B8D5813DCDF3BBEC50265860CCC885E606F47'
    'compiler-rt' = '1A8F1058753F1BA890DE984E48F0242A3A5C29A6A8F2ED9FD813F36985387E8D'
    'libcxx' = '539DD7AED86E8A4F12CBDD0E6C50C189C7D74847E4FECC64CE2C6EE3A01DA38B'
    'libcxxabi' = 'E2B35BE49F7284A45B7BACA8FC7B3AB7440E7902392B2528A457816B5BB2A15C'
    'libunwind' = 'B5EFEBCACA80879234098E52D1725E6D9EB8FB96A19FCE625D39184B705F7B6D'
    'lld' = 'F7891568956E34643EB6A0DB1462DB30820D40D7266E2A78063F2FE233ECE5A0'
    'openmp' = 'FDAD1758A9E1F9D5A81E18879B3406772115EDC92C24BFA36B70C654F325E8E4'
}
foreach ($lib in $licenses.Keys) {
    $file = Get-PinnedArchive "$lib-LICENSE.txt" "https://raw.githubusercontent.com/llvm/llvm-project/llvmorg-23.1.8/$lib/LICENSE.TXT" $licenses[$lib]
    Copy-Item -LiteralPath $file -Destination $notices
}

# Only extract x64 Windows components. Keep system headers and import libraries intact.
$bins = @('clang++.exe','clang.exe','clang-23.exe','ld.lld.exe','libLLVM-23.dll',
          'libclang-cpp.dll','libc++.dll','libunwind.dll','libwinpthread-1.dll',
          'libomp.dll','libclang_rt.asan_dynamic-x86_64.dll','mingw32-common.cfg',
          'x86_64-w64-windows-gnu.cfg','x86_64-pc-windows-gnu.cfg')
$zip = [IO.Compression.ZipFile]::OpenRead($llvm)
try {
    foreach ($entry in $zip.Entries) {
        if (!$entry.Name -or !$entry.FullName.StartsWith("$archive/")) { continue }
        $rel = $entry.FullName.Substring($archive.Length+1)
        if (!(($rel.StartsWith('bin/') -and $entry.Name -in $bins) -or
              $rel -eq 'LICENSE.TXT' -or $rel.StartsWith('include/') -or
              $rel.StartsWith('lib/clang/23/include/') -or
              $rel -like 'lib/clang/23/lib/windows/*x86_64*' -or
              $rel.StartsWith('x86_64-w64-mingw32/lib/') -or
              $rel.StartsWith('x86_64-w64-mingw32/share/') -or
              $rel.StartsWith('share/libc++/'))) { continue }
        $dest = [IO.Path]::GetFullPath((Join-Path $toolchain $rel))
        if (!$dest.StartsWith($toolchain + '\', [StringComparison]::OrdinalIgnoreCase)) {
            throw 'Invalid LLVM-MinGW archive path'
        }
        [void][IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($dest))
        [IO.Compression.ZipFileExtensions]::ExtractToFile($entry,$dest)
    }
} finally { $zip.Dispose() }
foreach ($file in $bins) {
    if (![IO.File]::Exists("$toolchain\bin\$file")) { throw "Missing toolchain component: $file" }
}
Copy-Item -LiteralPath "$toolchain\LICENSE.TXT" -Destination "$notices\llvm-LICENSE.txt"
Copy-Item -Path "$toolchain\x86_64-w64-mingw32\share\mingw32\COPYING*" -Destination $notices
[IO.File]::WriteAllText("$Stage\toolchain.version", $archive + [char]10)
[IO.Compression.ZipFile]::ExtractToDirectory($nsis,$WorkDir)
Copy-Item -LiteralPath "$WorkDir\nsis-3.11\COPYING" -Destination "$Stage\licenses\NSIS-COPYING.txt"
return "$WorkDir\nsis-3.11\makensis.exe"
