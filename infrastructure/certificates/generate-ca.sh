#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OUT_DIR="${SCRIPT_DIR}/out"
mkdir -p "${OUT_DIR}"

if [[ ! -f "${OUT_DIR}/nexora-root-ca.crt" ]]; then
  openssl genrsa -out "${OUT_DIR}/nexora-root-ca.key" 4096
  openssl req -x509 -new -nodes -key "${OUT_DIR}/nexora-root-ca.key" -sha256 -days 1825 \
    -subj "/C=IN/ST=Karnataka/L=Bengaluru/O=Nexora Technologies/OU=Internal PKI/CN=Nexora Lab Root CA" \
    -out "${OUT_DIR}/nexora-root-ca.crt"
fi

openssl genrsa -out "${OUT_DIR}/nexora-wildcard.key" 2048
openssl req -new -key "${OUT_DIR}/nexora-wildcard.key" -out "${OUT_DIR}/nexora-wildcard.csr" \
  -config "${SCRIPT_DIR}/openssl-san.cnf"
openssl x509 -req -in "${OUT_DIR}/nexora-wildcard.csr" \
  -CA "${OUT_DIR}/nexora-root-ca.crt" -CAkey "${OUT_DIR}/nexora-root-ca.key" -CAcreateserial \
  -out "${OUT_DIR}/nexora-wildcard.crt" -days 825 -sha256 \
  -extensions req_ext -extfile "${SCRIPT_DIR}/openssl-san.cnf"

chmod 600 "${OUT_DIR}"/*.key
echo "Certificates generated in ${OUT_DIR}"
