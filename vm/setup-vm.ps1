param([switch]$AcknowledgeDisposableVm,[switch]$EnableTestSigning,[switch]$EnableVerifier)
. "$PSScriptRoot/common.ps1"
if (!$AcknowledgeDisposableVm) { throw 'Create a VM checkpoint, then pass -AcknowledgeDisposableVm inside the guest' }
Set-Content -LiteralPath "$PSScriptRoot/.lab-vm" -Value $env:COMPUTERNAME
Assert-Lab
if ($EnableTestSigning) { Invoke-Native bcdedit @('/set','testsigning','on'); Write-Host 'Reboot required; Secure Boot policy may prevent this setting.' }
if ($EnableVerifier) { Invoke-Native verifier @('/standard','/driver','FuzzTemplate.sys'); Write-Host 'Reboot required. Recovery: verifier /reset in Safe Mode.' }
Write-Host 'Configure kernel crash dumps and pagefile in guest System Properties. Preserve checkpoint outside guest.'
