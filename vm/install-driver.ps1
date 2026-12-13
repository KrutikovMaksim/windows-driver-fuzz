. "$PSScriptRoot/common.ps1"
Assert-Lab
$driver=(Resolve-Path -LiteralPath "$script:Root/build/driver/FuzzTemplate.sys").Path
if (Get-Service -Name FuzzTemplate -ErrorAction SilentlyContinue) { throw 'FuzzTemplate service already exists; remove it explicitly first' }
Invoke-Native sc.exe @('create','FuzzTemplate','type=','kernel','start=','demand','binPath=', $driver)
try { Invoke-Native sc.exe @('start','FuzzTemplate') }
catch { & sc.exe delete FuzzTemplate; throw }
