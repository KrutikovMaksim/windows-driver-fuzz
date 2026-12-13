param([string]$Profile='regular')
. "$PSScriptRoot/../../scripts/common.ps1"
$exe="$script:Root/build/$Profile/ioctl_client.exe"
$result=& $exe '\\.\FuzzTemplate' "$script:Root/fuzz/corpus/sum"
if ($LASTEXITCODE -ne 0) { throw 'IOCTL client failed' }
$obj=$result | ConvertFrom-Json
if (!$obj.ok -or $obj.value -ne 8 -or $obj.bytes -ne 4) { throw 'Unexpected driver response' }
$result=& $exe '\\.\FuzzTemplate' "$script:Root/fuzz/corpus/bad-length"
if ($LASTEXITCODE -ne 0) { throw 'IOCTL client failed' }
$obj=$result | ConvertFrom-Json
if ($obj.ok -or $obj.error -ne 87) { throw 'Malformed input was not rejected as expected' }
