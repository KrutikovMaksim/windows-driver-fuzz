param([Parameter(Mandatory)][string]$Input,[string]$Profile='asan-coverage',[switch]$Ioctl)
. "$PSScriptRoot/../../scripts/common.ps1"
if ($Ioctl) { & "$script:Root/build/$Profile/ioctl_client.exe" '\\.\FuzzTemplate' $Input }
else { & "$script:Root/build/$Profile/replay.exe" $Input }
if ($LASTEXITCODE -ne 0) { throw 'Reproducer failed; preserve stderr and dump' }
