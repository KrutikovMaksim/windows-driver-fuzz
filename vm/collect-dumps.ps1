param([Parameter(Mandatory)][string]$Run)
. "$PSScriptRoot/common.ps1"
Assert-Lab
$dest=Join-Path $Run 'crashes'
New-Item -ItemType Directory -Path $dest -Force | Out-Null
foreach ($p in @("$env:SystemRoot/MEMORY.DMP","$env:SystemRoot/Minidump")) {
    if (Test-Path -LiteralPath $p) { Copy-Item -LiteralPath $p -Destination $dest -Recurse -Force }
}
Write-Host 'Dumps may include earlier crashes: correlate timestamps with manifest and cases.jsonl.'
