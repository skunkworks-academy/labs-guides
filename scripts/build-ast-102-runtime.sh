#!/usr/bin/env bash
# GitHub-hosted disposable runner only. Build stage has network; runtime does not.
set -euo pipefail
umask 077
[[ ${GITHUB_ACTIONS:-} == true && ${RUNNER_ENVIRONMENT:-} == github-hosted ]] || {
  echo "Refusing installation outside a disposable GitHub-hosted runner" >&2; exit 2;
}
version=${1:?exact version required}
case "$version" in 22.12.0|24.0.0) ;; *) exit 2;; esac
archive="asterisk-$version.tar.gz"
manifest="asterisk-$version.sha256"
upstream=https://downloads.asterisk.org/pub/telephony/asterisk
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
cd "$work"
# Check the exact archive against both official distribution channels.
curl --fail --silent --show-error --location --retry 3 --proto '=https' "$upstream/$archive" -o "$archive"
curl --fail --silent --show-error --location --retry 3 --proto '=https' "$upstream/$manifest" -o "$manifest"
curl --fail --silent --show-error --location --retry 3 --proto '=https' \
  -H 'Accept: application/vnd.github+json' \
  "https://api.github.com/repos/asterisk/asterisk/releases/tags/$version" -o release.json
python3 - "$archive" "$manifest" "$version" <<'PY'
import hashlib, json, pathlib, re, sys
archive, manifest, version = sys.argv[1:]
release = json.loads(pathlib.Path("release.json").read_text())
assert release["tag_name"] == version and not release["draft"] and not release["prerelease"], "Unexpected release metadata"
assets = [a for a in release["assets"] if a["name"] == archive]
assert len(assets) == 1, "Exact release asset not found"
digest = assets[0].get("digest", "")
assert re.fullmatch(r"sha256:[0-9a-f]{64}", digest), "No publisher asset digest; fail closed"
parts = pathlib.Path(manifest).read_text().split()
assert len(parts) == 2 and parts[1].lstrip("*") == archive, "Unexpected upstream checksum manifest"
actual = hashlib.file_digest(open(archive, "rb"), "sha256").hexdigest()
assert actual == parts[0].lower() == digest[7:], "Artifact digest mismatch"
print("Exact upstream release archive digest verified:", actual)
print("Independent OpenPGP signer trust is NOT established by this check.")
PY
sudo apt-get update -q
sudo apt-get install -y --no-install-recommends build-essential pkg-config \
  libedit-dev libjansson-dev libsqlite3-dev libxml2-dev uuid-dev libssl-dev \
  libncurses-dev libcurl4-openssl-dev libspeexdsp-dev libnewt-dev liburiparser-dev \
  libcap-dev iproute2 nftables openssl python3 ca-certificates
tar -xzf "$archive"
cd "asterisk-$version"
./configure --prefix=/usr --sysconfdir=/etc --localstatedir=/var \
  --libdir=/usr/lib --with-pjproject-bundled
make -j2
sudo make install
sudo make samples
# No make config, no system service, no daemon outside isolated namespaces.
[[ ! -e /run/asterisk/asterisk.pid ]] || { echo "Unexpected pre-existing PBX"; exit 1; }
/usr/sbin/asterisk -V | grep -Fx "Asterisk $version"
