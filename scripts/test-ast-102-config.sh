#!/usr/bin/env bash
# Static generation tests: no Asterisk runtime, sockets or root required.
set -euo pipefail
cd "$(dirname "$0")/.."
gen=tracks/asterisk/AST-102/generate-config.sh
bash -n "$gen"
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
bash "$gen" 10.77.102.10 "$tmp/a"
bash "$gen" 192.168.70.10 "$tmp/b"
for bad in 8.8.8.8 0.0.0.0 127.0.0.1 172.32.0.1 10.999.0.1 010.0.0.1 '10.0.0.1:5060' '10.0.0.1;test'; do
  if bash "$gen" "$bad" "$tmp/rejected" >/dev/null 2>&1; then
    echo "Accepted invalid address" >&2; exit 1
  fi
  test ! -e "$tmp/rejected"
done
if bash "$gen" 10.77.102.10 "$tmp/a" >/dev/null 2>&1; then
  echo "Overwrote an existing output directory" >&2; exit 1
fi
for dir in a b; do
  test "$(stat -c '%a' "$tmp/$dir")" = 700
  for f in pjsip.conf extensions.conf rtp.conf http.conf manager.conf ari.conf modules.conf softphone-credentials.tsv; do
    test "$(stat -c '%a' "$tmp/$dir/$f")" = 600
  done
  p="$tmp/$dir/pjsip.conf"
  d="$tmp/$dir/extensions.conf"
  for type in endpoint auth aor; do
    test "$(grep -c "^type=$type$" "$p")" = 3
  done
  test "$(grep -c '^auth_type=digest$' "$p")" = 3
  test "$(grep -c '^max_contacts=1$' "$p")" = 3
  test "$(grep -c '^direct_media=no$' "$p")" = 3
  for ext in 1000 1001 1002; do
    grep -Fxq "username=$ext" "$p"
    grep -Fxq "auth=auth-$ext" "$p"
    grep -Fxq "aors=$ext" "$p"
    grep -Fxq "exten => $ext,1,Dial(PJSIP/$ext,20)" "$d"
  done
  grep -Fxq 'exten => _XXXX,1,Hangup(1)' "$d"
  test "$(grep -c 'same => n,Hangup()' "$d")" = 3
  grep -Fxq 'rtpstart=10000' "$tmp/$dir/rtp.conf"
  grep -Fxq 'rtpend=10100' "$tmp/$dir/rtp.conf"
  for service in http manager ari; do
    grep -Fxq 'enabled=no' "$tmp/$dir/$service.conf"
  done
  for module in pbx_dundi res_hep res_hep_pjsip res_hep_rtcp res_stun_monitor; do
    grep -Fxq "noload => $module.so" "$tmp/$dir/modules.conf"
  done
  test "$(grep -Ec '^password=[0-9a-f]{48}
  test "$(grep '^password=' "$p" | sort -u | wc -l)" = 3
  test "$(wc -l < "$tmp/$dir/softphone-credentials.tsv")" = 4
  while IFS=$'\t' read -r user password; do
    [[ $user == username ]] && continue
    grep -Fxq "password=$password" "$p"
  done < "$tmp/$dir/softphone-credentials.tsv"
done
grep -Fxq 'bind=10.77.102.10:5060' "$tmp/a/pjsip.conf"
grep -Fxq 'bind=192.168.70.10:5060' "$tmp/b/pjsip.conf"
test "$(cat "$tmp/a/softphone-credentials.tsv" "$tmp/b/softphone-credentials.tsv" | tail -n +2 | grep -v '^username' | cut -f2 | sort -u | wc -l)" = 6
echo "AST-102 static configuration tests passed (not live PBX tests)."
 "$p")" = 3
  test "$(grep '^password=' "$p" | sort -u | wc -l)" = 3
  test "$(wc -l < "$tmp/$dir/softphone-credentials.tsv")" = 4
  while IFS=$'\t' read -r user password; do
    [[ $user == username ]] && continue
    grep -Fxq "password=$password" "$p"
  done < "$tmp/$dir/softphone-credentials.tsv"
done
grep -Fxq 'bind=10.77.102.10:5060' "$tmp/a/pjsip.conf"
grep -Fxq 'bind=192.168.70.10:5060' "$tmp/b/pjsip.conf"
test "$(cat "$tmp/a/softphone-credentials.tsv" "$tmp/b/softphone-credentials.tsv" | tail -n +2 | grep -v '^username' | cut -f2 | sort -u | wc -l)" = 6
echo "AST-102 static configuration tests passed (not live PBX tests)."
