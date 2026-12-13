param([Parameter(Mandatory)][string]$Run,[string]$Profile='asan-coverage')
. "$PSScriptRoot/../common.ps1"
Invoke-Lab coverage $Run --profile $Profile
