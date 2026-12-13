. "$PSScriptRoot/common.ps1"
Assert-Lab
$svc=Get-Service -Name FuzzTemplate -ErrorAction SilentlyContinue
if ($svc) {
    if ($svc.Status -ne 'Stopped') { Invoke-Native sc.exe @('stop','FuzzTemplate'); $svc.WaitForStatus('Stopped',[TimeSpan]::FromSeconds(20)) }
    Invoke-Native sc.exe @('delete','FuzzTemplate')
}
