param([ValidateSet('libfuzzer','ioctl')][string]$Mode='libfuzzer',
      [ValidateSet('regular','coverage','asan-coverage')][string]$Profile='asan-coverage',[int]$Seconds=60)
. "$PSScriptRoot/../common.ps1"
Invoke-Lab run --mode $Mode --profile $Profile --seconds $Seconds
