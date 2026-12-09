FROM ubuntu:noble-20261120.1

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y --no-install-recommends \
    samba \
    samba-ad-dc \
    samba-ad-provision \
    samba-dsdb-modules \
    samba-vfs-modules \
    krb5-user \
    winbind \
    ldb-tools \
    ldap-utils \
    dnsutils \
    ca-certificates \
    attr \
    acl \
    python3 \
    && rm -rf /var/lib/apt/lists/*

COPY entrypoint.sh /usr/local/bin/entrypoint.sh
COPY ou-structure.ldif /opt/nexora/ou-structure.ldif
COPY groups.ldif /opt/nexora/groups.ldif
RUN sed -i 's/\r$//' /usr/local/bin/entrypoint.sh /opt/nexora/ou-structure.ldif /opt/nexora/groups.ldif && \
    chmod +x /usr/local/bin/entrypoint.sh

# LDAP 389, LDAPS 636, Kerberos 88, DNS 53, SMB 445, Global Catalog 3268
EXPOSE 53 53/udp 88 88/udp 135 389 445 464 464/udp 636 3268 3269

ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]
