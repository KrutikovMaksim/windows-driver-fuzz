param([switch]$Install)
$ErrorActionPreference='Stop'
if (!$Install) { Write-Host 'Run with -Install to install LLVM, CMake and Ninja through winget. Install VS C++ Build Tools and matching SDK/WDK separately (docs/BUILD.md).'; exit 0 }
foreach ($id in @('LLVM.LLVM','Kitware.CMake','Ninja-build.Ninja')) {
    & winget install --id $id --exact --accept-package-agreements --accept-source-agreements
    if ($LASTEXITCODE -ne 0) { throw "Installation failed: $id" }
}
