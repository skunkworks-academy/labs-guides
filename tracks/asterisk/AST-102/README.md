# AST-102: Installing and Configuring Asterisk

## Lab status

| Attribute | Value |
|---|---|
| Status | Draft — live runtime acceptance pending |
| Level | Beginner / practical |
| Duration | 150 minutes (allow extra build time) |
| Track | VoIP & PBX |
| Baseline | Asterisk 22.12.0 LTS candidate; Asterisk 24 LTS compatibility pending |
| Provider | Skunkworks Academy |

## Learning objectives

Install a verified supported Asterisk build; configure PJSIP transport, authenticated endpoint, AoR and contact; implement internal-only dial-plan routing; register three synthetic accounts; demonstrate bidirectional audio and failure handling; capture redacted evidence and reset the sandbox.

## Scenario

A training office requires Reception (1000), Instructor Desk (1001) and Lab Support (1002). Each has a numeric PJSIP endpoint and username matching its dialled extension. This lab is independently assessable: the scenario and configuration generator are provided, regardless of AST-101 results.

## Prerequisites

Linux CLI, IP networking, SIP and RTP fundamentals. AST-101 is recommended preparation, not a required submission. Instructor supplies a clean VM, staged source and dependencies, tested softphones and a private network.

## Isolated runtime requirements

- One disposable Ubuntu Server 24.04 LTS VM, proposed 4 vCPU, 4–8 GiB RAM, 25 GiB disk; three isolated softphone profiles (on two or three clients) with G.711 mu-law support and audio devices.
- Dedicated per-learner private IPv4 network (example 10.77.102.0/24 only if assigned by the provider; actual PBX IP supplied by instructor). No public IP, bridged corporate LAN, cross-learner access, port forwarding, PSTN/ITSP trunks or external dial plan.
- Deny unsolicited ingress and runtime Internet egress. Allow only assigned clients to PBX UDP 5060 (SIP) and UDP 10000–10100 (RTP), return traffic, and instructor-managed SSH/console over a separate controlled management path. Client RTP ports must also allow corresponding PBX media traffic. Enforce at network boundary and host, including IPv6. No shared NAT across learners.
- SIP/UDP and unencrypted RTP are permitted solely inside the disposable private subnet; production deployment requires a separate TLS/SRTP/security design. Disable HTTP, AMI and ARI; no credentials in Git, screenshots, public issues or evidence.
- Stage signed/checksummed sources, bundled dependency downloads and OS packages before isolation. Do not start Asterisk while build-time outbound access is available. Instructor verifies firewall, routes and no public/cross-learner reachability before startup.
- Generate separate random 192-bit hex credentials locally for each endpoint on each run. Keep them in the private lab only. Destroy VM, clients and credential files after evidence capture.

## Timing

| Stage | Minutes |
|---|---:|
| Isolation and orientation | 15 |
| Verified installation | 40 |
| Configuration and startup | 30 |
| Registration and call tests | 35 |
| Independent diagnostic and evidence | 20 |
| Cleanup | 10 |
| Total | 150 |

## Task 1 — Verify and install

On a fresh disposable VM only, confirm isolation with the instructor. The instructor stages the exact upstream release archive and its separately authenticated SHA-256 manifest (verify signature/provenance before use); check security advisories before authorising the build. Do not use a moving current archive or an unverified third-party image.

~~~bash
# From the instructor-approved staging directory:
sha256sum -c asterisk-22.12.0.sha256
tar -xzf asterisk-22.12.0.tar.gz
cd asterisk-22.12.0
# Dependencies and bundled pjproject sources must already be staged.
./configure --prefix=/usr --sysconfdir=/etc --localstatedir=/var --with-pjproject-bundled
make -j2
sudo make install
# Fresh VM only; overwrites sample configuration.
sudo make samples
~~~

Instructor prepares dependencies using the official prerequisites guidance in a controlled build phase (contrib/scripts/install_prereq install on approved Ubuntu snapshot, with its required downloads staged). Never install samples on a production system. Use the official build guide if configuration fails. Do not run make config or enable an automatic service for this disposable exercise.

Create a dedicated local service identity if it does not already exist. Ensure that no pre-existing Asterisk service is active; the instructor should supply a clean image with no conflicting process.

~~~bash
getent group asterisk || sudo groupadd --system asterisk
id asterisk >/dev/null 2>&1 || sudo useradd --system --gid asterisk --home-dir /var/lib/asterisk --shell /usr/sbin/nologin asterisk
sudo install -d -o asterisk -g asterisk -m 0750 /run/asterisk /var/log/asterisk /var/spool/asterisk /var/lib/asterisk
# These are lab-only writable data directories on the disposable VM:
sudo chown -R asterisk:asterisk /var/log/asterisk /var/spool/asterisk /var/lib/asterisk
/usr/sbin/asterisk -V
~~~

Record the version and manifest check result, not the archive itself. If a source build cannot be completed, an instructor-provided exact-version image may be used as remediation; label the build criterion not demonstrated until the learner completes a supervised installation.

## Task 2 — Configure PJSIP

From the checked-out AST-102 guide directory, substitute the assigned private PBX address (do not use the example blindly).

~~~bash
ip -br -4 addr
# Generate into a NEW private directory; does not modify system config.
out="$(mktemp -d)/config"
bash generate-config.sh 10.77.102.10 "$out"
# Review the config locally; never copy passwords into evidence.
for f in pjsip.conf extensions.conf rtp.conf http.conf manager.conf ari.conf modules.conf; do
  sudo install -o root -g asterisk -m 0640 "$out/$f" "/etc/asterisk/$f"
done
~~~

The generator defines one private UDP transport and three endpoint/auth/AoR objects, with digest authentication, one contact per AoR, ulaw and direct_media=no. The endpoint and AoR deliberately share a numeric section name but have different object types. Each endpoint references its own auth object, with a unique generated password. No outbound registration or trunk is created. The dial plan has explicit internal routes, a 20-second Dial timeout, status logging and an unassigned four-digit rejection. The management interfaces are disabled. The generated module configuration also excludes DUNDi distributed dialling, HEP capture and external STUN monitoring. At idle, the only permitted reachable service is the explicitly configured private SIP UDP 5060 binding. PJPROJECT may allocate internal DNS-client wildcard UDP sockets on changing ephemeral ports; do not expose them. Verify their identity and prove the host/network default-deny policy blocks traffic to those sockets from each assigned client. Unclassified sockets, unexpected services, or failed denial tests block acceptance. Active RTP/RTCP media is confined to the assigned lab media range and network boundary. Inspect the files and explain the mapping before startup.

~~~ini
; Dial-plan illustration (complete config produced by generator)
[internal]
exten => 1000,1,Dial(PJSIP/1000,20)
 same => n,NoOp(AST102 status: ${DIALSTATUS})
 same => n,Hangup()
~~~

## Task 3 — Start and inspect

Instructor removes build-time Internet access and approves the private network. Start the PBX in one console, as the unprivileged service identity:

~~~bash
sudo -u asterisk /usr/sbin/asterisk -f -vv
~~~

In a separate approved console:

~~~bash
sudo -u asterisk /usr/sbin/asterisk -rx 'core show version'
sudo -u asterisk /usr/sbin/asterisk -rx 'module show like chan_pjsip.so'
sudo -u asterisk /usr/sbin/asterisk -rx 'pjsip show transports'
sudo -u asterisk /usr/sbin/asterisk -rx 'pjsip show endpoints'
sudo -u asterisk /usr/sbin/asterisk -rx 'dialplan show internal'
sudo ss -luntp
~~~

Check that the expected module, transport, three endpoints and internal routes exist and that there is no unauthorised service reachability. Inspect socket ownership, classify any additional sockets and prove denial using firewall evidence. Stop for unknown sockets, unexpected reachable services, failed denial tests or configuration errors. Transport bind changes require a full stop/start; for ordinary endpoint changes use pjsip reload and for dial-plan changes use dialplan reload, then recheck.

## Task 4 — Register and test

Configure the three instructor-approved softphone profiles with the assigned PBX IP, UDP 5060, each numeric username/auth username, and its matching locally generated password from the private output directory's softphone-credentials.tsv. Disable STUN, TURN, external account provisioning and external proxies; use G.711 mu-law. Do not paste credentials into the CLI log or submit the TSV.

~~~bash
sudo -u asterisk /usr/sbin/asterisk -rx 'pjsip show contacts'
sudo -u asterisk /usr/sbin/asterisk -rx 'core show channels'
~~~

Record actual results separately from expectations. Confirm both parties can hear each other for at least five seconds on each answered call. During a call check core show channels; after hanging up verify channels clear. Use only synthetic speech.

| ID | Test | Expected |
|---|---|---|
| T1 | Register 1000, 1001, 1002 | Three contacts (one per AoR) |
| T2 | 1000 calls 1001 | Rings, answers, two-way audio, clears |
| T3 | 1001 calls 1002 | Rings, answers, two-way audio, clears |
| T4 | 1002 calls 1000 | Rings, answers, two-way audio, clears |
| T5 | Dial 9999; then 12345 | Both rejected; no external call or alternate target |
| T6 | Unregister 1002 (verify absent), then call it | No connected call; diagnostic status observed; re-register |
| T7 | From a fresh unregistered profile, try wrong password for 1002 after unregistering | Authentication fails and no contact appears; restore correct account |
| T8 | Leave 1001 ringing without answer | No answer after configured timeout; no forwarding; clear call |

No exact SIP response code or DIALSTATUS is promised for every client. Record what is observed. Do not send test traffic to external networks.

## Task 5 — Independent diagnosis

Instructor supplies one fault from the controlled list (wrong password, incorrect endpoint context or unmatched codec), introduced only after a working snapshot. Diagnose using version, endpoint/contact and dial-plan CLI output, fix only the affected configuration, and rerun the failed test and one positive test. Restore the baseline; do not expose SIP debug containing credentials or real identifiers. Record root cause, change, before/after evidence and outcome. If no runtime is available, this criterion is not demonstrated, not replaced by a written prediction.

## Evidence submission

Use the [evidence template](evidence-template.md). Submit version/provenance check, isolation attestation, redacted configuration excerpt, CLI evidence, eight observed test rows, fault diagnosis and cleanup confirmation. No secrets, raw packet captures, actual public addresses, names or emails. Submit privately via instructor-approved LMS.

## Instructor review rubric

| Criterion | Points | Full-credit evidence |
|---|---:|---|
| Installation and provenance | 15 | Verified manifest and learner installation; supported version shown |
| Isolation and credential hygiene | 20 | Approved private boundary, listeners reviewed, unique secrets not disclosed, interfaces disabled |
| PJSIP and dial plan | 20 | Correct transport, three authenticated endpoint/AoR mappings, exact routes and rejection |
| Runtime validation | 25 | T1–T8 observed with evidence; audio and negative tests verified |
| Diagnosis | 15 | Root cause, targeted correction, failed-test retest and positive regression |
| Evidence and cleanup | 5 | Redacted, readable evidence and confirmed reset |
| Total | 100 | |

Full points for all required evidence; half for partial demonstration; zero for absent/incorrect evidence. Suggested pass 75/100 subject to Academy approval. Mandatory safety gate: isolation, credential hygiene, positive bidirectional call, negative authentication/rejection, and cleanup must pass regardless of score. No runtime evidence means live competence is not demonstrated. Assess independently of AST-101.

## Cleanup

Stop the foreground PBX via sudo -u asterisk /usr/sbin/asterisk -rx 'core stop now' (or instructor console), unregister/close softphones, remove generated secrets from the sandbox, verify no PBX process remains and destroy/revert the learner VM and client state. Instructor confirms teardown and revocation; evidence retains only redacted synthetic data.

## Badge mapping

Proposed Academy internal achievement: Asterisk Installation and PJSIP Configuration, subject to acceptance and assessment approval. No vendor certification claim.

## Next lab

Proposed AST-103: Dial-plan Applications, Voicemail and Call Forwarding. Not yet authored; independent assessment with its own starter environment.

## References

- [Asterisk lifecycle](https://docs.asterisk.org/About-the-Project/Asterisk-Versions/)
- [Official download directory](https://downloads.asterisk.org/pub/telephony/asterisk/)
- [Installation prerequisites and build](https://docs.asterisk.org/Getting-Started/Installing-Asterisk/Installing-Asterisk-From-Source/)
- [Bundled pjproject](https://docs.asterisk.org/Getting-Started/Installing-Asterisk/Installing-Asterisk-From-Source/Prerequisites/PJSIP-pjproject/)
- [PJSIP configuration relationships](https://docs.asterisk.org/Configuration/Channel-Drivers/SIP/Configuring-res_pjsip/PJSIP-Configuration-Sections-and-Relationships/)
- [PJSIP authentication](https://docs.asterisk.org/Configuration/Channel-Drivers/SIP/Configuring-res_pjsip/PJSIP-Authentication/)
- [Dial-plan matching](https://docs.asterisk.org/Configuration/Dialplan/Pattern-Matching/)

## Automated runtime review

See the [automated runtime acceptance contract](runtime-acceptance.md) for the PR-only synthetic integration matrix, evidence limitations and current instructor gates. CI is not learner evidence and cannot change the draft status automatically.
