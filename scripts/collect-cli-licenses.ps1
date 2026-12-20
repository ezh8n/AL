[CmdletBinding()]
param([Parameter(Mandatory)][string]$Destination)
$ErrorActionPreference = 'Stop'
$compiler = (Get-Command g++.exe -CommandType Application | Select-Object -First 1).Source
$prefix = Split-Path -Parent (Split-Path -Parent $compiler)
$base = Join-Path $prefix 'share\licenses'
# Static GCC runtime notices come from the same MSYS2 installation as the compiler.
# Older MSYS2 versions kept the GCC runtimes together. New toolchains
# split libgcc, libstdc++ and cc-libs. Keep all supplied notices, and
# normalize the two required files to the documented distribution paths.
$runtime = @('gcc-libs','libgcc','libstdc++','cc-libs','gcc') | Where-Object {
    Test-Path -LiteralPath (Join-Path $base $_) -PathType Container
}
if (!$runtime) { throw "Missing GCC runtime notices under $base" }
foreach ($name in (@($runtime) + @('crt','libwinpthread','winpthreads'))) {
    $from = Join-Path $base $name
    if (!(Test-Path -LiteralPath $from -PathType Container)) { throw "Missing MSYS2 license directory $from" }
    $to = Join-Path $Destination $name
    New-Item -Path $to -ItemType Directory -Force | Out-Null
    Get-ChildItem -LiteralPath $from -File | Copy-Item -Destination $to
}
$bundle = Join-Path $Destination 'gcc-libs'
[void][IO.Directory]::CreateDirectory($bundle)
foreach ($file in 'COPYING.RUNTIME','COPYING3') {
    $provider = $runtime | Where-Object {
        Test-Path -LiteralPath (Join-Path $base "$_\$file") -PathType Leaf
    } | Select-Object -First 1
    if (!$provider) { throw "Missing $file in $runtime" }
    if ($provider -ne 'gcc-libs') {
        Copy-Item -LiteralPath (Join-Path $base "$provider\$file") -Destination $bundle
    }
}
foreach ($name in @('gcc-libs\COPYING.RUNTIME','gcc-libs\COPYING3','crt\COPYING','libwinpthread\COPYING')) {
    if (!(Test-Path -LiteralPath (Join-Path $Destination $name))) { throw "Missing license $name" }
}
@("ezc Windows x64", (& $compiler --version | Select-Object -First 1),
  'Static runtime components include GCC runtime libraries and the MinGW-w64 CRT.',
  'See gcc-libs/COPYING.RUNTIME and accompanying notices. The GCC compiler is not bundled.') |
    Set-Content -LiteralPath (Join-Path $Destination 'NOTICE.txt') -Encoding UTF8
