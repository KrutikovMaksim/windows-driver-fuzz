Set-StrictMode -Version Latest
$ErrorActionPreference='Stop'
$script:Root=Split-Path $PSScriptRoot -Parent
function Assert-Lab {
    if (!(Test-Path -LiteralPath "$PSScriptRoot/.lab-vm")) { throw 'Initialize a disposable VM with setup-vm.ps1 -AcknowledgeDisposableVm' }
    $p=New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
    if (!$p.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) { throw 'Administrator required inside VM' }
}
function Invoke-Native {
    param([string]$Exe,[string[]]$Arguments)
    & $Exe @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Exe failed: $LASTEXITCODE" }
}
