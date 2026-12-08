#!/usr/bin/env python3
"""Synthetic AST-102 integration checks; root only for network namespaces/ownership.
No real SIP provider, public address, packet capture, uploaded audio or credentials.
Requires the exact upstream build already installed on a disposable hosted runner.
"""
import csv
import ipaddress
import json
import math
import os
import pathlib
import pwd
import re
import secrets
import shutil
import signal
import struct
import subprocess as sp
import sys
import tempfile
import time
import wave

ROOT = pathlib.Path(__file__).resolve().parents[1]
AST = "/usr/sbin/asterisk"
USER = "ast102-ci"
PBX_IP = "10.77.102.10"
PBX_NS = "ast102-pbx"
CLIENT_NS = "ast102-clients"
ACCOUNTS = ("1000", "1001", "1002")
CONFIG_FILES = ("pjsip.conf", "extensions.conf", "rtp.conf", "http.conf",
                "manager.conf", "ari.conf", "modules.conf")
CLIENT_DIALPLAN = """[incoming]
exten => _XXXX,1,Ringing()
 same => n,Wait(1)
 same => n,Answer()
 same => n,Echo()
 same => n,Hangup()

[send]
exten => s,1,MixMonitor(mixed.wav,r(rx.wav))
 same => n,Playback(lab-tone)
 same => n,Wait(1)
 same => n,StopMixMonitor()
 same => n,Hangup()
"""

def run(*args, check=True, timeout=30):
    return sp.run(args, check=check, timeout=timeout, text=True,
                  stdout=sp.PIPE, stderr=sp.STDOUT)

def require(condition, message):
    if not condition:
        raise RuntimeError(message)

def eventually(predicate, message, timeout=30):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if predicate():
            return
        time.sleep(0.5)
    raise RuntimeError(message)

def assert_startup_listeners(output, expected_ips, report=True, *,
                             ephemeral_range=None, owner_pid=None, family=4):
    """Classify sockets, NOT reachable services.

    Default remains SIP-only. At most two wildcard UDP ephemeral sockets across the IPv4/IPv6 views
    can be classified as protected candidates, only with verified ownership.
    The caller must independently prove that each candidate is firewalled.
    """
    expected = set(expected_ips)
    seen = set()
    candidates = set()
    unexpected = []
    for line in output.splitlines():
        if not line.strip():
            continue
        fields = line.split()
        if len(fields) < 6:
            unexpected.append("unparseable socket row")
            continue
        protocol, state = fields[:2]
        address, sep, port_text = fields[4].rpartition(":")
        address = address.strip("[]")
        wildcard = "0.0.0.0" if family == 4 else "::"
        if address == "*":
            address = wildcard
        if not sep or not port_text.isascii() or not port_text.isdecimal():
            unexpected.append("unparseable local endpoint")
            continue
        port = int(port_text)
        owners = re.findall(r'\("([^"]+)",pid=(\d+),fd=\d+\)', line)
        owned = (owner_pid is not None and bool(owners) and
                 set(owners) == {("asterisk", str(owner_pid))})
        if owner_pid is not None and not owned:
            unexpected.append("socket ownership mismatch")
            continue
        if protocol == "udp" and state == "UNCONN" and address in expected and port == 5060:
            if address in seen:
                unexpected.append("duplicate SIP binding")
            seen.add(address)
            continue
        if (owned and ephemeral_range is not None and protocol == "udp"
                and state == "UNCONN" and address == wildcard
                and ephemeral_range[0] <= port <= ephemeral_range[1]
                and port != 5060 and not 10000 <= port <= 10100):
            if port in candidates:
                unexpected.append("duplicate ephemeral binding")
            candidates.add(port)
            continue
        try:
            ip = ipaddress.ip_address(address)
            scope = ("wildcard" if ip.is_unspecified else "loopback" if ip.is_loopback
                     else "ipv6" if ip.version == 6 else "other-ipv4")
        except ValueError:
            scope = "wildcard" if address == "*" else "unclassified"
        proto = protocol if protocol in ("udp", "tcp") else "other"
        unexpected.append(f"{proto}/{scope}/{port}")
    require(not unexpected, "Unexpected PBX listener(s): " + ", ".join(unexpected))
    require(seen == expected, "Private SIP transport missing")
    require(len(candidates) <= 2, "Unexpected number of wildcard ephemeral sockets")
    if report:
        print(f"IDLE SOCKETS: SIP bindings={len(seen)}/{len(expected)}; "
              f"ephemeral candidates={sorted(candidates)} (deny tests required)", flush=True)
    return candidates


def listener_self_test():
    ip = "10.77.102.10"
    valid = f"udp UNCONN 0 0 {ip}:5060 0.0.0.0:*"
    assert_startup_listeners(valid, {ip}, False)
    owner = ' users:(("asterisk",pid=123,fd=9))'
    sip = valid + owner
    candidate = lambda port: f"udp UNCONN 0 0 0.0.0.0:{port} 0.0.0.0:*" + owner
    kwargs = {"ephemeral_range": (32768, 60999), "owner_pid": 123}
    require(assert_startup_listeners(sip + "\n" + candidate(51192) + "\n" + candidate(53415),
                                    {ip}, False, **kwargs) == {51192, 53415},
            "Protected candidates were not classified correctly")
    cases = {
        "DUNDi wildcard": sip + "\n" + candidate(4520),
        "wildcard SIP": candidate(5060),
        "TCP SIP": sip + f"\ntcp LISTEN 0 128 {ip}:5060 0.0.0.0:*" + owner,
        "IPv6": sip + "\nudp UNCONN 0 0 [::]:5060 [::]:*" + owner,
        "idle RTP": sip + f"\nudp UNCONN 0 0 {ip}:10000 0.0.0.0:*" + owner,
        "malformed": sip + "\ninvalid socket record",
        "missing": "",
        "wrong owner": sip + "\n" + candidate(51192).replace("pid=123", "pid=456"),
        "too many ephemeral sockets": sip + "\n" + "\n".join(candidate(p) for p in (51192, 53415, 43656)),
        "no ephemeral classification without owner": valid + "\n" + candidate(51192),
        "duplicate SIP": sip + "\n" + sip,
    }
    for name, output in cases.items():
        try:
            options = {} if name == "no ephemeral classification without owner" else kwargs
            assert_startup_listeners(output, {ip}, False, **options)
        except RuntimeError:
            continue
        raise RuntimeError("Listener regression test incorrectly accepted " + name)
    require(assert_startup_listeners("udp UNCONN 0 0 *:45373 *:*" + owner,
                                    set(), False, family=6, **kwargs) == {45373},
            "IPv6 resolver candidate classification failed")
    for output in ("udp UNCONN 0 0 [::]:5060 [::]:*" + owner,
                   "udp UNCONN 0 0 [::1]:45373 [::]:*" + owner):
        try:
            assert_startup_listeners(output, set(), False, family=6, **kwargs)
        except RuntimeError:
            continue
        raise RuntimeError("IPv6 policy accepted a non-candidate socket")
    print("PASS: socket policy regression (3 classification cases, 13 rejected cases)")


def install_pbx_firewall(ips):
    """Install a namespace-local default-deny policy before starting Asterisk."""
    clients = ", ".join(ips[ext] for ext in ACCOUNTS)
    media = "\n".join(
        f"ip saddr {PBX_IP} ip daddr {ips[ext]} udp dport {11000+200*i}-{11100+200*i} accept"
        for i, ext in enumerate(ACCOUNTS))
    rules = f"""table inet ast102_ci {{
        counter denied_input {{ }}
        counter denied_output {{ }}
        chain input {{
            type filter hook input priority 0; policy drop;
            ip saddr {{ {clients} }} ip daddr {PBX_IP} udp dport 5060 accept
            ip saddr {{ {clients} }} ip daddr {PBX_IP} udp dport 10000-10100 accept
            counter name denied_input drop
        }}
        chain output {{
            type filter hook output priority 0; policy drop;
            ip saddr {PBX_IP} ip daddr {{ {clients} }} udp dport 5060 accept
            {media}
            counter name denied_output drop
        }}
    }}"""
    # Only the PBX namespace is modified; never modify host firewall rules.
    result = sp.run(("ip", "netns", "exec", PBX_NS, "nft", "-f", "-"),
                    input=rules, text=True, stdout=sp.PIPE, stderr=sp.STDOUT, timeout=20)
    require(result.returncode == 0, "Unable to install namespace-local default-deny firewall")
    for chain in ("input", "output"):
        data = json.loads(run("ip", "netns", "exec", PBX_NS, "nft", "-j", "list",
                              "chain", "inet", "ast102_ci", chain).stdout)
        definitions = [x["chain"] for x in data["nftables"] if "chain" in x]
        require(len(definitions) == 1 and definitions[0]["policy"] == "drop"
                and definitions[0]["hook"] == chain, "Firewall chain is not default-deny")
    print("PASS: namespace-local default-deny ingress and egress policy installed", flush=True)


def drop_count(name):
    data = json.loads(run("ip", "netns", "exec", PBX_NS, "nft", "-j", "list",
                          "counter", "inet", "ast102_ci", name).stdout)
    values = [x["counter"]["packets"] for x in data["nftables"] if "counter" in x]
    require(len(values) == 1, "Firewall drop counter missing")
    return values[0]


def assert_udp_blocked(ns, source, destination, port, counter):
    # Send exactly one synthetic UDP datagram before any clients start.
    # The firewall drop counter, not absence of a reply, is the evidence.
    before = drop_count(counter)
    run(*namespace_cmd(ns, "python3", "-c",
                       "import errno,socket,sys\n"
                       "s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)\n"
                       "s.bind((sys.argv[1],0))\n"
                       "try:\n s.sendto(b'AST102 firewall probe',(sys.argv[2],int(sys.argv[3])))\n"
                       "except OSError as exc:\n"
                       " if exc.errno not in (errno.EPERM,errno.EACCES): raise\n",
                       source, destination, str(port)))
    eventually(lambda: drop_count(counter) > before,
               f"Firewall did not demonstrate blocking UDP destination port {port}", 3)


def verify_protected_sockets(ips, candidates):
    for ext in ACCOUNTS:
        for port in sorted({4520, 5038, 8088, 53} | candidates):
            assert_udp_blocked(CLIENT_NS, ips[ext], PBX_IP, port, "denied_input")
    assert_udp_blocked(PBX_NS, PBX_IP, ips["1000"], 53, "denied_output")
    print(f"PASS: all three clients blocked from each of {len({4520, 5038, 8088, 53} | candidates)} "
          "unapproved UDP ports; PBX DNS egress blocked", flush=True)


def namespace_cmd(ns, *args):
    return ("ip", "netns", "exec", ns, "runuser", "-u", USER, "--", *args)

class Instance:
    def __init__(self, root, name, ns, uid, gid, ip):
        self.root = root / name
        self.ns = ns
        self.ip = ip
        self.uid, self.gid = uid, gid
        self.proc = None
        self.root.mkdir()
        for d in ("etc", "run", "log", "db", "spool", "data", "data/sounds", "spool/monitor", "cache", "keys", "agi"):
            (self.root / d).mkdir(parents=True, exist_ok=True)
        self.cfg = self.root / "etc/asterisk.conf"
        self.log = self.root / "log/console.log"
        self.full_log = self.root / "log/runtime.log"
        self.socket = self.root / "run/asterisk.ctl"
        # astdatadir is private, but Asterisk requires the installed XML docs at startup.
        # Copy public upstream assets only, never the host database, credentials or spool.
        documentation = pathlib.Path("/var/lib/asterisk/documentation")
        require((documentation / "core-en_US.xml").is_file(), "Installed core XML documentation missing")
        shutil.copytree(documentation, self.root / "data/documentation")
        self.cfg.write_text(f"""[directories]
astetcdir => {self.root}/etc
astmoddir => /usr/lib/asterisk/modules
astvarlibdir => {self.root}/data
astdbdir => {self.root}/db
astkeydir => {self.root}/keys
astdatadir => {self.root}/data
astagidir => {self.root}/agi
astspooldir => {self.root}/spool
astrundir => {self.root}/run
astlogdir => {self.root}/log
astcachedir => {self.root}/cache
astsbindir => /usr/sbin
[options]
defaultlanguage = en
verbose = 3
[files]
astctlpermissions = 0600
""")
        self.write("logger.conf", "[logfiles]\nconsole => notice,warning,error,verbose\nruntime.log => notice,warning,error,verbose(3)\n")
    def write(self, name, content):
        dest = self.root / "etc" / name
        dest.write_text(content)
        os.chown(dest, self.uid, self.gid)
        dest.chmod(0o600)
    def prepare(self):
        for path in (self.root, *self.root.rglob("*")):
            os.chown(path, self.uid, self.gid)
            path.chmod(0o700 if path.is_dir() else 0o600)
    def cli(self, command, check=True):
        result = run(*namespace_cmd(self.ns, AST, "-C", str(self.cfg), "-s", str(self.socket), "-rx", command),
                     check=False, timeout=40)
        if check and result.returncode:
            raise RuntimeError("Asterisk CLI failed: " + command.split()[0])
        return result.stdout
    def startup_diagnostics(self):
        # Report only fixed labels and metadata, never raw logs, configuration or secrets.
        logs = self.log_text()
        if self.log.exists():
            logs += "\n" + self.log.read_text(errors="replace")
        patterns = {
            "permissions": r"permission denied|operation not permitted",
            "documentation": r"could not open xml|documentation.*(?:missing|failed|not found)|failed to load external entity",
            "stasis": r"stasis initialization failed|cannot update type.*stasis",
            "database": r"database.*(?:failed|unable|error)|astdb.*(?:failed|unable|error)",
            "module": r"error loading module|unable to load module|undefined symbol|cannot open shared object",
            "socket": r"unable to connect|unable to bind|address already in use|control socket",
            "configuration": r"unable to load config|unable to parse|could not create an object|error parsing",
            "fatal": r"asterisk exiting|fatal error|segmentation fault",
        }
        categories = [label for label, pattern in patterns.items() if re.search(pattern, logs, re.I)]
        print(f"STARTUP {self.root.name}: exit={self.proc.poll() if self.proc else None}; "
              f"control_socket={self.socket.is_socket()}; "
              f"diagnostic_categories={','.join(categories) or 'none classified'}", flush=True)
    def start(self):
        self.prepare()
        for file in (self.cfg, self.root / "data/documentation/core-en_US.xml",
                     pathlib.Path("/usr/lib/asterisk/modules/chan_pjsip.so")):
            require(run(*namespace_cmd(self.ns, "test", "-r", str(file)), check=False).returncode == 0,
                    "Required runtime file is missing or unreadable: " + file.name)
        require(run(*namespace_cmd(self.ns, "test", "-x", AST), check=False).returncode == 0,
                "Asterisk binary is not executable by the lab user")
        for d in ("run", "log", "db", "spool", "cache"):
            require(run(*namespace_cmd(self.ns, "test", "-w", str(self.root / d)), check=False).returncode == 0,
                    "Required runtime directory is not writable: " + d)
        with self.log.open("a") as log:
            self.proc = sp.Popen(namespace_cmd(self.ns, AST, "-C", str(self.cfg), "-f", "-n", "-vvv"),
                                 stdin=sp.DEVNULL, stdout=log, stderr=sp.STDOUT,
                                 cwd=self.root, start_new_session=True)
        def ready():
            require(self.proc.poll() is None, "Asterisk terminated before CLI readiness")
            return self.socket.is_socket() and bool(re.search(r"(?m)^Asterisk [0-9]", self.cli("core show version", False)))
        try:
            eventually(ready, "PBX/client startup failed", 45)
            eventually(lambda: bool(re.search(r"(?m)^\s*chan_pjsip\.so\s+.*\bRunning\b", self.cli("module show like chan_pjsip.so", False))),
                       "PJSIP module unavailable")
        except (RuntimeError, sp.TimeoutExpired):
            self.startup_diagnostics()
            raise
        print(f"PASS: {self.root.name} CLI ready and PJSIP running", flush=True)
        # No root daemon: verify the namespace's only Asterisk process identity.
        pids = run("ip", "netns", "pids", self.ns).stdout.split()
        found = False
        for pid in pids:
            try:
                if pathlib.Path(f"/proc/{pid}/comm").read_text().strip() == "asterisk":
                    owner = pathlib.Path(f"/proc/{pid}").stat().st_uid
                    require(owner == self.uid, "Asterisk unexpectedly running as root")
                    found = True
            except FileNotFoundError:
                continue
        require(found, "No unprivileged Asterisk process observed")
    def stop(self):
        if self.proc is None:
            return
        if self.proc.poll() is None:
            try:
                self.cli("core stop now", False)
                self.proc.wait(timeout=15)
            except (sp.TimeoutExpired, RuntimeError):
                try:
                    os.killpg(self.proc.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                self.proc.wait(timeout=5)
        self.proc = None
    def log_text(self):
        # Use one append-only stream for offsets in per-call assertions.
        return self.full_log.read_text(errors="replace") if self.full_log.exists() else ""
    def idle(self):
        return bool(re.search(r"(?m)^\s*0 active channels\s*$", self.cli("core show channels count", False)))

def client_config(ext, ip, password):
    return f"""[client-udp]
type=transport
protocol=udp
bind={ip}:5060

[pbx]
type=endpoint
transport=client-udp
context=incoming
disallow=all
allow=ulaw
direct_media=no
media_address={ip}
bind_rtp_to_media_address=yes
from_user={ext}
outbound_auth=local-auth
aors=pbx-aor

[local-auth]
type=auth
auth_type=digest
username={ext}
password={password}

[pbx-aor]
type=aor
contact=sip:{PBX_IP}:5060

[pbx-identify]
type=identify
endpoint=pbx
match={PBX_IP}/32

[registration]
type=registration
transport=client-udp
server_uri=sip:{PBX_IP}:5060
client_uri=sip:{ext}@{PBX_IP}:5060
contact_user={ext}
outbound_auth=local-auth
expiration=300
retry_interval=5
max_retries=2
auth_rejection_permanent=yes
"""

def client_dialplan(client, noanswer=False):
    text = CLIENT_DIALPLAN.replace("mixed.wav", str(client.root / "spool/monitor/mixed.wav")).replace("rx.wav", str(client.root / "spool/monitor/rx.wav"))
    if noanswer:
        text = text.replace("same => n,Answer()\n same => n,Echo()", "same => n,Wait(25)")
    return text

def make_tone(path):
    # Synthetic 440 Hz, 6-second signal; no personal speech.
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(8000)
        wav.writeframes(b"".join(struct.pack("<h", int(8000 * math.sin(2*math.pi*440*i/8000)))
                                 for i in range(48000)))

def returned_tone(path):
    # Verify received-only audio, not the local transmit recording.
    if not path.exists():
        return False
    try:
        with wave.open(str(path), "rb") as wav:
            if (wav.getnchannels(), wav.getsampwidth(), wav.getframerate()) != (1, 2, 8000):
                return False
            raw = wav.readframes(wav.getnframes())
        if len(raw) < 2 * 8000 * 3:
            return False
        samples = struct.unpack("<" + "h" * (len(raw)//2), raw)
        # Search 0.25s windows for both energy and 440 Hz correlation.
        good = 0
        n = 2000
        s = [math.sin(2*math.pi*440*i/8000) for i in range(n)]
        c = [math.cos(2*math.pi*440*i/8000) for i in range(n)]
        for start in range(0, len(samples)-n+1, n):
            frame = samples[start:start+n]
            power = sum(x*x for x in frame)
            if power <= n*500*500:
                continue
            coherence = 2*(sum(x*y for x,y in zip(frame,s))**2 +
                           sum(x*y for x,y in zip(frame,c))**2)/(n*power)
            if coherence > 0.50:
                good += 1
        return good >= 12  # at least three seconds of returned 440 Hz tone
    except (OSError, EOFError, wave.Error, struct.error):
        return False

def main():
    require(os.geteuid() == 0 and os.getenv("GITHUB_ACTIONS") == "true"
            and os.getenv("RUNNER_ENVIRONMENT") == "github-hosted",
            "Runtime harness restricted to disposable hosted CI")
    version = sys.argv[1]
    require(version in ("22.12.0", "24.0.0"), "Unexpected version")
    require(run(AST, "-V").stdout.strip() == "Asterisk " + version, "Wrong installed version")
    account = pwd.getpwnam(USER)
    uid, gid = account.pw_uid, account.pw_gid
    created = []
    instances = []
    tmp = tempfile.TemporaryDirectory(prefix="ast102-ci-")
    root = pathlib.Path(tmp.name)
    os.chown(root, 0, gid)
    root.chmod(0o750)
    try:
        # Two private namespaces linked only to each other; no host-side veth,
        # default route, bridge, NAT, or externally reachable SIP listener.
        for ns in (PBX_NS, CLIENT_NS):
            run("ip", "netns", "add", ns)
            created.append(ns)
            run("ip", "-n", ns, "link", "set", "lo", "up")
            run("ip", "netns", "exec", ns, "sysctl", "-qw", "net.ipv6.conf.all.disable_ipv6=1")
            run("ip", "netns", "exec", ns, "sysctl", "-qw", "net.ipv6.conf.default.disable_ipv6=1")
        run("ip", "link", "add", "ast102-p", "netns", PBX_NS, "type", "veth",
            "peer", "name", "ast102-c", "netns", CLIENT_NS)
        run("ip", "-n", PBX_NS, "addr", "add", PBX_IP+"/24", "dev", "ast102-p")
        run("ip", "-n", PBX_NS, "link", "set", "ast102-p", "up")
        run("ip", "-n", CLIENT_NS, "link", "set", "ast102-c", "up")
        ips = {ext: f"10.77.102.{20+i}" for i,ext in enumerate(ACCOUNTS)}
        for ip in ips.values():
            run("ip", "-n", CLIENT_NS, "addr", "add", ip+"/24", "dev", "ast102-c")
        for ns in created:
            require(not run("ip", "-n", ns, "route", "show", "default").stdout.strip(), "Unexpected default route")
            require(not run("ip", "-n", ns, "-6", "addr", "show").stdout.strip(),
                    "Unexpected assigned IPv6 address")
            require(not run("ip", "-n", ns, "-6", "route", "show", "table", "all").stdout.strip(),
                    "Unexpected IPv6 route")
            require(run("ip", "-n", ns, "route", "get", "203.0.113.1", check=False).returncode != 0,
                    "Unexpected external route")
        print("PASS: isolated namespace topology; no IPv4/IPv6 default route", flush=True)
        install_pbx_firewall(ips)

        generated = root / "generated"
        run("bash", str(ROOT / "tracks/asterisk/AST-102/generate-config.sh"), PBX_IP, str(generated))
        with (generated / "softphone-credentials.tsv").open() as stream:
            credentials = {row["username"]: row["password"] for row in csv.DictReader(stream, delimiter="\t")}
        require(set(credentials) == set(ACCOUNTS) and len(set(credentials.values())) == 3,
                "Incorrect synthetic credentials")
        server = Instance(root, "pbx", PBX_NS, uid, gid, PBX_IP)
        instances.append(server)
        # Reproduce learner sample configuration overlay, preserving isolated instance paths.
        for p in pathlib.Path("/etc/asterisk").glob("*.conf"):
            if p.name not in ("asterisk.conf", "logger.conf", *CONFIG_FILES):
                shutil.copyfile(p, server.root / "etc" / p.name)
        for f in CONFIG_FILES:
            server.write(f, (generated / f).read_text())
        server.start()
        # Disallow unused networking modules even if they happen not to bind.
        for module in ("pbx_dundi.so", "res_hep.so", "res_hep_pjsip.so",
                       "res_hep_rtcp.so", "res_stun_monitor.so"):
            result = server.cli("module show like " + module)
            require(re.search(r"(?m)^\s*0 modules loaded\s*$", result),
                    "Unneeded network module loaded: " + module)
        pids = [int(p) for p in run("ip", "netns", "pids", PBX_NS).stdout.split()
                if pathlib.Path(f"/proc/{p}/comm").read_text().strip() == "asterisk"]
        require(len(pids) == 1 and pathlib.Path(f"/proc/{pids[0]}").stat().st_uid == uid,
                "Unexpected PBX process ownership")
        ephemeral = tuple(map(int, run("ip", "netns", "exec", PBX_NS, "sysctl", "-n",
                                       "net.ipv4.ip_local_port_range").stdout.split()))
        require(len(ephemeral) == 2 and 1024 <= ephemeral[0] <= ephemeral[1] <= 65535,
                "Invalid kernel ephemeral port range")
        listeners = run("ip", "netns", "exec", PBX_NS, "ss", "-H", "-4", "-lntup").stdout
        candidates4 = assert_startup_listeners(listeners, {PBX_IP},
                                               ephemeral_range=ephemeral, owner_pid=pids[0])
        listeners6 = run("ip", "netns", "exec", PBX_NS, "ss", "-H", "-6", "-lntup").stdout
        candidates6 = assert_startup_listeners(listeners6, set(), family=6,
                                               ephemeral_range=ephemeral, owner_pid=pids[0])
        require(len(candidates4) + len(candidates6) <= 2,
                "Unexpected combined number of wildcard ephemeral sockets")
        # No IPv6 addresses/routes, and the inet firewall accepts IPv4 only.
        # Probe even IPv6 candidate port numbers through IPv4 to cover dual-stack binds.
        verify_protected_sockets(ips, candidates4 | candidates6)
        print("PASS: unprivileged PBX; private SIP and media-only firewall boundary verified", flush=True)

        clients = {}
        def start_client(ext, password):
            client = clients[ext]
            client.write("pjsip.conf", client_config(ext, ips[ext], password))
            client.start()
        for i, ext in enumerate(ACCOUNTS):
            client = Instance(root, "client-"+ext, CLIENT_NS, uid, gid, ips[ext])
            instances.append(client)
            clients[ext] = client
            for name in ("http.conf", "manager.conf", "ari.conf", "modules.conf"):
                client.write(name, (generated/name).read_text())
            client.write("extensions.conf", client_dialplan(client))
            client.write("rtp.conf", f"[general]\nrtpstart={11000+200*i}\nrtpend={11100+200*i}\n")
            make_tone(client.root / "data/sounds/lab-tone.wav")
            start_client(ext, credentials[ext])
        def contact(ext):
            return bool(re.search(r"(?m)^\s*Contact:\s+"+ext+r"/sip:", server.cli("pjsip show contacts", False)))
        for ext in ACCOUNTS:
            eventually(lambda ext=ext: contact(ext), "T1 registration missing for " + ext)
        print("PASS T1: three authenticated contacts", flush=True)

        def clear():
            eventually(lambda: server.idle() and all(c.idle() for c in clients.values() if c.proc is not None),
                       "Active channels did not clear")
        def call(src, dest, expected, receiver=None):
            clear()
            caller = clients[src]
            rx = caller.root / "spool/monitor/rx.wav"
            rx.unlink(missing_ok=True)
            before_server = len(server.log_text())
            before_receiver = len(clients[receiver].log_text()) if receiver else 0
            caller.cli(f"channel originate PJSIP/{dest}@pbx extension s@send")
            if expected == "tone":
                eventually(lambda: returned_tone(rx), "No received 440 Hz audio on "+src+" to "+dest, 45)
                require(re.search(r"Executing \["+receiver+r"@incoming:\d+\] Echo\(", clients[receiver].log_text()[before_receiver:]),
                        "Expected destination did not execute Echo")
            else:
                eventually(lambda: re.search(expected, server.log_text()[before_server:], re.I),
                           "Expected negative route evidence missing", 50)
                require(not rx.exists(), "Rejected/unanswered call unexpectedly produced answered media")
            clear()

        for label, src, dst in (("T2","1000","1001"),("T3","1001","1002"),("T4","1002","1000")):
            call(src, dst, "tone", dst)
            print("PASS "+label+": returned synthetic tone through both call legs; channels cleared", flush=True)
        call("1000", "9999", r"Executing \[9999@internal:1\] Hangup")
        call("1000", "12345", r"extension ['\"]?12345['\"]?.*extension not found")
        print("PASS T5: unknown and unsupported-length numbers rejected", flush=True)
        clients["1002"].cli("pjsip send unregister registration")
        eventually(lambda: not contact("1002"), "T6 unregister not observed")
        clients["1002"].stop()
        call("1000", "1002", r"AST102 status: (CHANUNAVAIL|CONGESTION)")
        print("PASS T6: unregistered destination rejected", flush=True)
        start_client("1002", secrets.token_hex(24))
        eventually(lambda: "Rejected" in clients["1002"].cli("pjsip show registration registration", False),
                   "T7 failed-auth rejection not observed", 40)
        require(not contact("1002"), "T7 bad credentials created a contact")
        clients["1002"].stop()
        start_client("1002", credentials["1002"])
        eventually(lambda: contact("1002"), "T7 correct credential restoration failed")
        print("PASS T7: wrong password rejected; valid registration restored", flush=True)
        receiver = clients["1001"]
        receiver.write("extensions.conf", client_dialplan(receiver, noanswer=True))
        receiver.cli("dialplan reload")
        call("1000", "1001", r"AST102 status: NOANSWER")
        receiver.write("extensions.conf", client_dialplan(receiver))
        receiver.cli("dialplan reload")
        print("PASS T8: no-answer timeout; no connected media", flush=True)

        baseline = (generated/"pjsip.conf").read_text()
        server.write("pjsip.conf", baseline.replace("context=internal", "context=lab-fault", 1))
        server.cli("pjsip reload")
        eventually(lambda: "lab-fault" in server.cli("pjsip show endpoint 1000"), "Fault not applied")
        call("1000", "1001", r"extension ['\"]?1001['\"]?.*extension not found.*lab-fault")
        server.write("pjsip.conf", baseline)
        server.cli("pjsip reload")
        eventually(lambda: "lab-fault" not in server.cli("pjsip show endpoint 1000"), "Context not restored")
        call("1000", "1001", "tone", "1001")
        print("PASS: isolated context fault, correction and positive regression", flush=True)
    finally:
        for instance in reversed(instances):
            try:
                instance.stop()
            except Exception:
                pass
        for ns in reversed(created):
            for pid in run("ip", "netns", "pids", ns, check=False).stdout.split():
                try:
                    os.kill(int(pid), signal.SIGKILL)
                except ProcessLookupError:
                    pass
            run("ip", "netns", "delete", ns)
        tmp.cleanup()
        require(not root.exists(), "Temporary secret state not removed")
        require(all(not pathlib.Path("/run/netns", ns).exists() for ns in created), "Namespace cleanup failed")
        print("PASS: private namespaces and temporary credentials removed", flush=True)

if __name__ == "__main__":
    # Never emit exceptions containing raw CLI, config, authentication or audio.
    try:
        if sys.argv[1:] == ["--listener-self-test"]:
            listener_self_test()
        else:
            main()
    except RuntimeError as exc:
        print("FAIL:", str(exc), file=sys.stderr)
        sys.exit(1)
    except Exception as exc:
        print("FAIL: unexpected " + type(exc).__name__ + " (raw details withheld)", file=sys.stderr)
        sys.exit(1)
