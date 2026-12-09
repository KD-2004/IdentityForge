# Generates a local Nexora Root CA and SAN wildcard TLS certificate for *.nexora.test
# Uses OpenSSL (Git for Windows includes openssl.exe at C:\Program Files\Git\usr\bin\openssl.exe).
$ErrorActionPreference = "Stop"
$CertDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$OutDir = Join-Path $CertDir "out"
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null

$OpenSsl = (Get-Command openssl -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source -First 1)
if (-not $OpenSsl -and (Test-Path "C:\Program Files\Git\usr\bin\openssl.exe")) {
    $OpenSsl = "C:\Program Files\Git\usr\bin\openssl.exe"
}
if (-not $OpenSsl) {
    throw "OpenSSL not found. Install Git for Windows or OpenSSL."
}

$RootKey = Join-Path $OutDir "nexora-root-ca.key"
$RootCrt = Join-Path $OutDir "nexora-root-ca.crt"
$SrvKey  = Join-Path $OutDir "nexora-wildcard.key"
$SrvCsr  = Join-Path $OutDir "nexora-wildcard.csr"
$SrvCrt  = Join-Path $OutDir "nexora-wildcard.crt"
$SanCnf  = Join-Path $CertDir "openssl-san.cnf"

if (-not (Test-Path $RootCrt)) {
    & $OpenSsl genrsa -out $RootKey 4096
    & $OpenSsl req -x509 -new -nodes -key $RootKey -sha256 -days 1825 `
        -subj "/C=IN/ST=Karnataka/L=Bengaluru/O=Nexora Technologies/OU=Internal PKI/CN=Nexora Lab Root CA" `
        -out $RootCrt
}

& $OpenSsl genrsa -out $SrvKey 2048
& $OpenSsl req -new -key $SrvKey -out $SrvCsr -config $SanCnf
& $OpenSsl x509 -req -in $SrvCsr -CA $RootCrt -CAkey $RootKey -CAcreateserial `
    -out $SrvCrt -days 825 -sha256 -extensions req_ext -extfile $SanCnf

Write-Host "Certificates generated in $OutDir"
