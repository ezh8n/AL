#Requires -Version 7.2
# Exercise normal per-user setup only in a fresh hosted Windows Actions guest.
# No user creation or installation on a developer workstation or self-hosted runner.
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$DistributionDir,
    [Parameter(Mandatory)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$ExpectedManifestSha256,
    [Parameter(Mandatory)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$ProbeSha256,
    [Parameter(Mandatory)][string]$ReportPath
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
if (!$IsWindows -or $env:GITHUB_ACTIONS -ne 'true' -or $env:RUNNER_OS -ne 'Windows' -or
    $env:GITHUB_JOB -ne 'desktop' -or $env:EZ_RUNNER_ENVIRONMENT -ne 'github-hosted' -or
    $env:GITHUB_REF -ne 'refs/heads/main' -or $env:GITHUB_REPOSITORY -ne 'ezh8n/ez') {
    throw 'Requires the hosted desktop test job on main.'
}
$machine = Get-CimInstance Win32_ComputerSystem -Property Model,HypervisorPresent
if (!$machine.HypervisorPresent -or $machine.Model.Trim() -ne 'Virtual Machine') {
    throw 'Expected a dedicated virtual machine.'
}
$dist = (Resolve-Path -LiteralPath $DistributionDir).Path
$manifest = Join-Path $dist 'SHA256SUMS.txt'
if ((Get-FileHash -LiteralPath $manifest).Hash -ne $ExpectedManifestSha256) { throw 'Manifest mismatch' }
$entry = @([IO.File]::ReadAllLines($manifest) | Where-Object { $_ -cmatch '^[a-f0-9]{64}  ez-Setup-x64\.exe$' })
if ($entry.Count -ne 1) { throw 'Missing or duplicate installer' }
$digest = $entry[0].Substring(0,64)
$tag = 'eztest' + [guid]::NewGuid().ToString('N').Substring(0,10)
$root = Join-Path $env:PUBLIC $tag
$null = New-Item -ItemType Directory -Path $root
$setup = Join-Path $root 'ez-Setup-x64.exe'
Copy-Item -LiteralPath "$dist\ez-Setup-x64.exe" -Destination $setup
if ((Get-FileHash -LiteralPath $setup).Hash -ne $digest) { throw 'Installer mismatch' }
Copy-Item -LiteralPath "$PSScriptRoot\test-desktop-user.ps1" -Destination $root
$probe = Join-Path $root 'ez-studio-probe.exe'
Copy-Item -LiteralPath "$dist\..\ez-studio-probe.exe" -Destination $probe
if ((Get-FileHash -LiteralPath $probe).Hash -ne $ProbeSha256) { throw 'GUI probe mismatch' }
Copy-Item -LiteralPath "$PSScriptRoot\..\benchmarks\m5_gui.ps1" -Destination $root
$out = New-Item -ItemType Directory -Path "$root\result"
$pw = ConvertTo-SecureString ([guid]::NewGuid().ToString('N')+'aA7!') -AsPlainText -Force
Import-Module Microsoft.PowerShell.LocalAccounts
$account = New-LocalUser -Name $tag -Password $pw -Description 'Disposable Studio installation test'
try {
    $users = Get-LocalGroup -SID 'S-1-5-32-545'
    if ($account.SID.Value -notin @(Get-LocalGroupMember -Group $users | ForEach-Object { $_.SID.Value })) {
        Add-LocalGroupMember -Group $users -Member $account
    }
    $acl = Get-Acl -LiteralPath $out.FullName
    $acl.AddAccessRule([Security.AccessControl.FileSystemAccessRule]::new(
        $account.SID,'Modify','ContainerInherit,ObjectInherit','None','Allow'))
    Set-Acl -LiteralPath $out.FullName -AclObject $acl
    # Use a new logon environment. Only test input files and the expected SID
    # are shared with the second profile. It does not need workflow variables.
    $info = [Diagnostics.ProcessStartInfo]::new("$PSHOME\pwsh.exe")
    $info.WorkingDirectory = $root
    $info.UseShellExecute = $false
    $info.WindowStyle = 'Hidden'
    $info.LoadUserProfile = $true
    $info.UserName = $tag
    $info.Domain = '.'
    $info.Password = $pw
    foreach ($arg in '-NoProfile','-NonInteractive','-File',"$root\test-desktop-user.ps1",$account.SID.Value) {
        $info.ArgumentList.Add($arg)
    }
    $child = [Diagnostics.Process]::Start($info)
    if (!$child.WaitForExit(900000)) { throw 'Standard profile test timed out' }
    $evidence = "$root\result\check.json"
    if (!(Test-Path -LiteralPath $evidence)) { throw "No profile report, exit $($child.ExitCode)" }
    $data = Get-Content -LiteralPath $evidence -Raw | ConvertFrom-Json -AsHashtable
    $data.probe_sha256 = $ProbeSha256
    $data.manifest_sha256 = $ExpectedManifestSha256
    $data.installer_sha256 = $digest
    $data.github_hosted = $true
    $data.hypervisor_present = $true
    $data.os_version = [Environment]::OSVersion.Version.ToString()
    $json = $data | ConvertTo-Json -Depth 4 -Compress
    [IO.File]::WriteAllText([IO.Path]::GetFullPath($ReportPath,$PWD.Path),$json + [char]10)
    Write-Output "EZ_DESKTOP_REPORT=$json"
    if ($child.ExitCode -ne 0 -or $data.checks -ne 'PASS' -or $data.elevated -ne $false -or
        !$data.gui_tested -or !$data.restored -or !$data.uninstall_preserved_project -or !$data.uninstall_preserved_session) {
        throw "Profile test failed at $($data.stage), line $($data.line), type $($data.error_type), code $($data.code)"
    }
} finally {
    Remove-LocalUser -SID $account.SID
    $pw.Dispose()
}
