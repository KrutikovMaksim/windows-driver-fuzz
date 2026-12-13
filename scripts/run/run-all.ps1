param([ValidateSet('libfuzzer','ioctl')][string]$Mode='libfuzzer',[int]$Seconds=60,[switch]$LabVm)
. "$PSScriptRoot/../common.ps1"
Invoke-Lab build --profile asan-coverage
if ($Mode -eq 'ioctl') {
    if (!$LabVm) { throw 'IOCTL run requires -LabVm in a disposable test VM' }
    & "$script:Root/vm/install-driver.ps1"
    try {
        & "$script:Root/tests/integration/test-driver.ps1" -Profile asan-coverage
        Invoke-Lab run --mode ioctl --profile asan-coverage --seconds $Seconds
    }
    finally { & "$script:Root/vm/uninstall-driver.ps1" }
} else { Invoke-Lab run --mode libfuzzer --profile asan-coverage --seconds $Seconds }
