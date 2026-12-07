#!/usr/bin/env bash
# Generate lab-only configuration into a NEW private directory. No root, network or system writes.
set -euo pipefail
umask 077

if [[ $# -ne 2 ]]; then
  echo "Usage: bash generate-config.sh PRIVATE_PBX_IPV4 NEW_OUTPUT_DIR" >&2
  exit 2
fi
ip=$1
out=$2
if ! [[ $ip =~ ^(0|[1-9][0-9]{0,2})\.(0|[1-9][0-9]{0,2})\.(0|[1-9][0-9]{0,2})\.(0|[1-9][0-9]{0,2})$ ]]; then
  echo "Expected canonical private IPv4 address" >&2
  exit 2
fi
a=${BASH_REMATCH[1]}
b=${BASH_REMATCH[2]}
c=${BASH_REMATCH[3]}
d=${BASH_REMATCH[4]}
if (( a > 255 || b > 255 || c > 255 || d > 255 )); then
  echo "Invalid IPv4 octet" >&2
  exit 2
fi
if ! (( a == 10 || (a == 172 && b >= 16 && b <= 31) || (a == 192 && b == 168) )); then
  echo "Only RFC1918 addresses are permitted; instructor must verify actual interface and isolation" >&2
  exit 2
fi
command -v openssl >/dev/null
mkdir -- "$out"
cat > "$out/pjsip.conf" <<EOF
[lab-udp]
type=transport
protocol=udp
bind=$ip:5060
EOF
printf 'username\tpassword\n' > "$out/softphone-credentials.tsv"
for ext in 1000 1001 1002; do
  secret=$(openssl rand -hex 24)
  printf '%s\t%s\n' "$ext" "$secret" >> "$out/softphone-credentials.tsv"
  cat >> "$out/pjsip.conf" <<EOF

[$ext]
type=endpoint
transport=lab-udp
context=internal
disallow=all
allow=ulaw
direct_media=no
auth=auth-$ext
aors=$ext

[auth-$ext]
type=auth
auth_type=digest
username=$ext
password=$secret

[$ext]
type=aor
max_contacts=1
EOF
  unset secret
done
cat > "$out/extensions.conf" <<'EOF'
[internal]
exten => 1000,1,Dial(PJSIP/1000,20)
 same => n,NoOp(AST102 status: ${DIALSTATUS})
 same => n,Hangup()
exten => 1001,1,Dial(PJSIP/1001,20)
 same => n,NoOp(AST102 status: ${DIALSTATUS})
 same => n,Hangup()
exten => 1002,1,Dial(PJSIP/1002,20)
 same => n,NoOp(AST102 status: ${DIALSTATUS})
 same => n,Hangup()
exten => _XXXX,1,Hangup(1)
EOF
cat > "$out/rtp.conf" <<'EOF'
[general]
rtpstart=10000
rtpend=10100
EOF
cat > "$out/http.conf" <<'EOF'
[general]
enabled=no
EOF
cat > "$out/manager.conf" <<'EOF'
[general]
enabled=no
webenabled=no
EOF
cat > "$out/ari.conf" <<'EOF'
[general]
enabled=no
EOF
cat > "$out/modules.conf" <<'EOF'
[modules]
autoload=yes
noload => chan_iax2.so
noload => chan_mgcp.so
noload => chan_unistim.so
noload => chan_ooh323.so
noload => pbx_ael.so
noload => pbx_lua.so
noload => res_pjsip_config_wizard.so
; No distributed dialling, SIP capture or NAT monitoring in the isolated lab.
; DUNDi's installed sample configuration otherwise enables a wildcard UDP listener.
noload => pbx_dundi.so
noload => res_hep.so
noload => res_hep_pjsip.so
noload => res_hep_rtcp.so
noload => res_stun_monitor.so
EOF
echo "Generated lab-only files in $out; keep credentials private. Verify network isolation before installation."
