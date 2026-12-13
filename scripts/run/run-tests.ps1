param([string]$Profile='regular')
. "$PSScriptRoot/../common.ps1"
& ctest --test-dir "$script:Root/build/$Profile" --output-on-failure
if ($LASTEXITCODE -ne 0) { throw 'Tests failed' }
