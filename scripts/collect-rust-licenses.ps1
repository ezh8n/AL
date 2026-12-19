[CmdletBinding()]
param([Parameter(Mandatory)][string]$Destination)
$ErrorActionPreference = 'Stop'
$target = 'x86_64-pc-windows-msvc'
$dest = (New-Item -ItemType Directory -Force -Path $Destination).FullName
$sysroot = (& rustc --print sysroot)
$rust = Join-Path $sysroot 'share\doc\rust'
if (!(Test-Path -LiteralPath "$rust\COPYRIGHT-library.html")) {
    throw "Install rust-docs for the release toolchain before packaging"
}
Copy-Item -LiteralPath "$rust\COPYRIGHT-library.html" -Destination $dest
Copy-Item -LiteralPath "$rust\licenses" -Recurse -Destination $dest
$manifest = Join-Path $PSScriptRoot '..\studio\Cargo.toml'
$json = & cargo metadata --manifest-path $manifest --locked --offline --format-version 1 --filter-platform $target
if ($LASTEXITCODE) { throw 'Locked Windows dependency resolution failed' }
$packages = ($json | ConvertFrom-Json).packages
$notices = [System.Text.StringBuilder]::new()
[void]$notices.AppendLine("ez Studio | Windows x64 | $(& rustc --version)")
[void]$notices.AppendLine("Locked dependency inventory (includes build and optional dependencies).")
[void]$notices.AppendLine("For Apache-2.0 see licenses/Apache-2.0.txt. For Rust see COPYRIGHT-library.html.")
$boost = $packages | Where-Object name -eq 'error-code' | Select-Object -First 1
foreach ($p in ($packages | Sort-Object name,version)) {
    if ($p.name -eq 'ez-studio') { continue }
    if (!$p.license) { throw "Review unlicensed package $($p.name)" }
    $root = Split-Path -Parent $p.manifest_path
    $source = "https://crates.io/crates/$($p.name)/$($p.version)"
    [void]$notices.AppendLine("`n---- $($p.name) $($p.version) | $($p.license) | $source")
    [void]$notices.AppendLine(($p.authors -join ', '))
    $files = @([IO.Directory]::EnumerateFiles($root) | Where-Object {
        [IO.Path]::GetFileName($_) -match '^(licen[sc]e|notice|copyright|copying|unlicense)([-_.]|$)'
    })
    if ($p.name -eq 'epaint_default_fonts') {
        $fonts = @([IO.Directory]::EnumerateFiles("$root\fonts",'*.txt'))
        if ($fonts.Count -lt 4) { throw 'Missing font notices' }
        $files += $fonts
    }
    if ($p.name -eq 'clipboard-win') {
        # The published crate omits the standard BSL-1.0 text.
        $files += (Join-Path (Split-Path -Parent $boost.manifest_path) 'LICENSE')
    }
    if (!$files.Count) {
        if ($p.license -eq 'CC0-1.0') {
            [void]$notices.AppendLine('CC0 1.0 Universal https://creativecommons.org/publicdomain/zero/1.0/legalcode')
        } elseif ($p.license -match 'Apache-2.0') {
            [void]$notices.AppendLine('Apache-2.0 selected. See licenses/Apache-2.0.txt.')
        } else { throw "Missing notices for $($p.name)" }
    }
    foreach ($file in ($files | Sort-Object -Unique)) {
        [void]$notices.AppendLine("[$([IO.Path]::GetFileName($file))]")
        [void]$notices.AppendLine([IO.File]::ReadAllText($file))
    }
}
[IO.File]::WriteAllText("$dest\THIRD-PARTY.txt", $notices.ToString(), [Text.UTF8Encoding]::new($false))
