Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$script:Root = Split-Path $PSScriptRoot -Parent
function Invoke-Lab {
    & python "$script:Root/scripts/lab.py" @args
    if ($LASTEXITCODE -ne 0) { throw "lab.py failed ($LASTEXITCODE)" }
}
