param([string]$SignTool = "$PSScriptRoot/tools/signtool.exe")
. "$PSScriptRoot/common.ps1"
Assert-Lab
$driver=(Resolve-Path -LiteralPath "$script:Root/build/driver/FuzzTemplate.sys").Path
if (!(Test-Path -LiteralPath $SignTool)) { throw "SignTool not found: $SignTool" }
$before=(Get-FileHash -LiteralPath $driver -Algorithm SHA256).Hash
$cert=Get-ChildItem Cert:\LocalMachine\My |
    Where-Object { $_.Subject -eq 'CN=DriverFuzzLab' -and $_.HasPrivateKey -and $_.NotAfter -gt (Get-Date).AddDays(1) } |
    Sort-Object NotAfter -Descending | Select-Object -First 1
if (!$cert) {
    $cert=New-SelfSignedCertificate -Type CodeSigningCert -Subject 'CN=DriverFuzzLab' `
        -CertStoreLocation Cert:\LocalMachine\My -KeyAlgorithm RSA -KeyLength 2048 `
        -HashAlgorithm SHA256 -KeyExportPolicy NonExportable -NotAfter (Get-Date).AddYears(1)
}
$cerFile=Join-Path (Split-Path $driver -Parent) 'DriverFuzzLab.cer'
Export-Certificate -Cert $cert -FilePath $cerFile -Force | Out-Null
foreach ($storeName in @('Root','TrustedPublisher')) {
    $certPath="Cert:\LocalMachine\$storeName\$($cert.Thumbprint)"
    if (!(Test-Path -LiteralPath $certPath)) {
        Invoke-Native certutil.exe @('-addstore','-f',$storeName,$cerFile)
    }
    if (!(Test-Path -LiteralPath $certPath)) {
        throw "Certificate was not found in LocalMachine/$storeName after import"
    }
}
Invoke-Native $SignTool @('sign','/v','/fd','SHA256','/sha1',$cert.Thumbprint,'/s','My','/sm',$driver)
Invoke-Native $SignTool @('verify','/pa','/v',$driver)
$signature=Get-AuthenticodeSignature -LiteralPath $driver
if ($signature.Status -ne 'Valid' -or $signature.SignerCertificate.Thumbprint -ne $cert.Thumbprint) {
    throw "Signature verification failed: $($signature.Status)"
}
[ordered]@{
    timestamp_utc=(Get-Date).ToUniversalTime().ToString('o')
    computer=$env:COMPUTERNAME
    driver=$driver
    sha256_before=$before
    sha256_after=(Get-FileHash -LiteralPath $driver -Algorithm SHA256).Hash
    certificate_thumbprint=$cert.Thumbprint
    certificate_subject=$cert.Subject
    signature_status=$signature.Status.ToString()
    signtool_sha256=(Get-FileHash -LiteralPath $SignTool -Algorithm SHA256).Hash
} | ConvertTo-Json | Set-Content -LiteralPath (Join-Path (Split-Path $driver -Parent) 'signing.json') -Encoding UTF8
Write-Host 'Driver test signature verified. Details: build/driver/signing.json'
Write-Host 'The driver has NOT been loaded. Test-signing boot mode is a separate step.'
