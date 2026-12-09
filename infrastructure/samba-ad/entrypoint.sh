#!/usr/bin/env bash
set -euo pipefail

DOMAIN="${SAMBA_DOMAIN:-corp.nexora.test}"
REALM="${SAMBA_REALM:-CORP.NEXORA.TEST}"
NETBIOS="${SAMBA_NETBIOS:-CORP}"
ADMIN_PASS="${SAMBA_ADMIN_PASSWORD:-NexoraSambaAdmin2026!}"
BASE_DN="${SAMBA_BASE_DN:-DC=corp,DC=nexora,DC=test}"

if [[ ! -f /var/lib/samba/private/sam.ldb ]]; then
  echo "[samba-ad] Provisioning new AD domain: ${REALM} (${NETBIOS})"
  rm -f /etc/samba/smb.conf
  samba-tool domain provision \
    --server-role=dc \
    --use-rfc2307 \
    --dns-backend=SAMBA_INTERNAL \
    --realm="${REALM}" \
    --domain="${NETBIOS}" \
    --adminpass="${ADMIN_PASS}" \
    --option="ldap server require strong auth = no" \
    --option="dns forwarder = 1.1.1.1"

  cp /var/lib/samba/private/krb5.conf /etc/krb5.conf
  sed -i '/^\[global\]/a \    ldap server require strong auth = no' /etc/samba/smb.conf

  # Relax lab password complexity only for automated synthetic bulk loading if needed
  samba-tool domain passwordsettings set --complexity=off --min-pwd-length=8 --history-length=0

  echo "[samba-ad] Applying Nexora OUs and Groups to sam.ldb..."
  ldbadd -H /var/lib/samba/private/sam.ldb /opt/nexora/ou-structure.ldif || true
  ldbadd -H /var/lib/samba/private/sam.ldb /opt/nexora/groups.ldif || true
fi

echo "[samba-ad] Starting Samba AD DC for ${REALM}..."
exec samba -i --debuglevel=2
