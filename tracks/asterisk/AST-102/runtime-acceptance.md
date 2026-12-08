# AST-102 automated runtime acceptance

Status: candidate integration harness; not an accepted learner runtime.

## Scope

The PR-only GitHub Actions matrix compiles exact upstream Asterisk 22.12.0 (two fresh hosted runners) and 24.0.0 (one compatibility runner). No hosted Academy service, cloud resources, public endpoint, SIP trunk, deployment or release is created. Each job uses a fresh disposable Ubuntu 24.04 hosted runner.

The build stage downloads the release archive from the official Asterisk download server and compares its SHA-256 both to the official manifest and to the matching non-prerelease asset digest in the Asterisk project's GitHub release metadata. A mismatch or missing asset digest fails closed. These are two publisher-controlled distribution channels, not independent publisher-signature trust; an authenticated OpenPGP signing key and verified signature remain a separate owner/instructor release gate. The build still downloads bundled dependencies and OS packages during the preparation phase. OS package snapshots and transitive dependency hashes are not fully pinned; this is a version-pinned candidate build, not a bit-for-bit reproducible image.

Official sources reviewed 7 December 2026:
- [Asterisk 22.12.0 release](https://github.com/asterisk/asterisk/releases/tag/22.12.0) (5 November 2026)
- [Asterisk 24.0.0 release](https://github.com/asterisk/asterisk/releases/tag/24.0.0) (5 November 2026)
- [Official security advisories](https://www.asterisk.org/downloads/security-advisories/) and [GitHub advisory index](https://github.com/asterisk/asterisk/security/advisories) (latest entries visible during this review: 25 June 2026; absence of later entries is not an assertion of vulnerability-free software)
- [PJSIP outbound registration](https://docs.asterisk.org/Configuration/Channel-Drivers/SIP/Configuring-res_pjsip/Configuring-Outbound-Registrations/)
- [Asterisk directory structure](https://docs.asterisk.org/Fundamentals/Directory-and-File-Structure/)
- [CLI originate](https://docs.asterisk.org/Operation/Asterisk-Command-Line-Interface/Creating-and-Manipulating-Channels-from-the-CLI/)

## Runtime boundary

After the build, two Linux network namespaces are connected only to one another using a private veth pair (10.77.102.0/24). There is no host-side veth, forwarding, NAT, bridge, public interface or default route. IPv6 is disabled in these namespaces. The PBX and three synthetic Asterisk UAC instances run unprivileged with separate control sockets, database, spool and log paths. The PBX uses the canonical AST-102 generator output and sample configuration overlay. An unauthorised network listener or route fails the test. Only the namespace setup and cleanup need elevated permissions; the PBX/client processes do not run as root.

The synthetic UACs are not learner softphones; the CI harness does not prove browser/mobile usability, a provider's tenant boundary, or human hearing and speaking. It verifies returned synthetic audio by measuring a 440 Hz tone in the receive-only recording after traversing the PBX to the destination Echo application and back. No personal speech, SIP trace, raw log, configuration secret or recording is uploaded. Local temporary state and namespaces are destroyed even on failure.

## Evidence matrix

| Test | Automated evidence | Remaining instructor evidence |
|---|---|---|
| Release provenance | Exact archive digest matches both sources; expected binary version | Trusted signature and approved patch; staged offline build inputs |
| Isolation | No route outside pair, IPv6 disabled, private SIP listener, non-root daemon | Two actual learner VM network boundaries and independent denial tests |
| T1 | Three authenticated contacts | Actual learner softphone configuration |
| T2–T4 | Target Echo executed, returned synthetic tone, cleared channels | Human or accessible media observation on actual softphones |
| T5 | Unknown four-digit and unmatched-length route rejected | Learner captures observed negative result |
| T6 | Contact removed; unavailable destination cannot connect | Learner executes unregister and restore |
| T7 | Invalid registration rejected without contact; valid credentials restore | Learner demonstrates independent fault remediation |
| T8 | No-answer status; no answered media | Learner observes elapsed timeout and no forwarding |
| Context fault | Isolated endpoint context fault corrected; positive regression | Independent learner diagnosis, reasoning and evidence |
| Cleanup | Private namespaces and generated temporary files removed | Provider VM reset and credential revocation verified |

No green status is pre-populated in this contract. Inspect the specific workflow run and per-matrix logs before recording automated results. The CI matrix cannot award learner marks, approve a version for teaching, or authorise publication. Keep AST-102 draft until the separate VM, instructor, assessment-policy and Academy owner gates are satisfied.

## Running

The workflow is pull_request only, restricted to same-repository branches and GitHub-hosted Ubuntu 24.04 runners. It has read-only repository permissions, no deployment steps, no secrets or persistent credentials. Do not execute the build/harness on production, a shared training host or a self-hosted runner. CI may consume existing GitHub Actions quota; no new paid service is requested.

## Acceptance evidence — 7 December 2026

Initial matrix: [workflow 47772070516](https://github.com/skunkworks-academy/labs-guides/actions/runs/47772070516), head `ec74fd95462916b9540e98a1d6fb6c3e94e16aa4`.

| Candidate | Official archive / manifest / GitHub asset SHA-256 | Build | Isolated topology | CLI startup | Cleanup |
|---|---|---|---|---|---|
| 22.12.0 (both independent builds) | `f8b2ba98aac6c4ff3376bc0a2868bea6ed577ca684efb7ec739ae6e8ce6e35e2` | Pass | Pass | Fail | Pass |
| 24.0.0 | `ece42a75bc965180007c56b03f2fd1dc8484eb84fc4cddc090db0ee5d5da1af9` | Pass | Pass | Fail | Pass |

All three jobs reported PBX/client startup failure before registration or call tests. T1–T8, fault recovery and synthetic audio checks were not reached. The reported hashes are evidence from the build logs, not separately authenticated publisher signatures.

Code inspection identified a concrete missing dependency: the private astdatadir lacked the installed Asterisk XML documentation needed during core and module configuration. Upstream documents [the data-directory model](https://docs.asterisk.org/Fundamentals/Directory-and-File-Structure/) and has recorded [startup failure associated with XML documentation](https://downloads.asterisk.org/pub/telephony/asterisk/old-releases/ChangeLog-20.13.0.html). The harness now stages the installed public documentation tree for each instance, tests readability and writable runtime directories as the unprivileged account, uses the specific control socket, and reports classified startup failures rather than printing raw logs. A private verbose log supports later call assertions. No change to the lab marking rubric, network boundary, or generated credentials.

The omission is a plausible cause of the observed failure; the original logs did not expose the underlying Asterisk diagnostic. Successful reruns are required before attributing the entire failure to this defect. See the [upstream control-socket troubleshooting guidance](https://docs.asterisk.org/Deployment/Troubleshooting/Unable-to-connect-to-remote-Asterisk/). The runtime remains unaccepted; no production release.

## Listener-gate remediation — 7 December 2026

[Workflow 47782094431](https://github.com/skunkworks-academy/labs-guides/actions/runs/47782094431), head `64c0961e6a105341900f49c93ce4b24aba2f0d13`: all three matrix jobs passed archive digest verification, compilation, namespace isolation, PBX CLI readiness and PJSIP readiness. All three then failed the idle listener allowlist before T1. Namespace and credential cleanup passed. This supersedes the earlier startup failure, not the remaining runtime acceptance criteria.

The previous generator enabled module autoload and the harness copied installed sample configurations. The build log confirms compilation of `pbx_dundi.so`; the [upstream DUNDi sample](https://github.com/asterisk/asterisk/blob/master/configs/samples/dundi.conf.sample) specifies default UDP 4520 and a wildcard bind. DUNDi is unnecessary for AST-102 and a plausible source of the additional listener. The failing logs withheld its actual identity, so the exact socket owner is not yet demonstrated. The canonical generator now excludes DUNDi, HEP capture and STUN monitoring; HEP exclusions also follow the [upstream sample module configuration](https://github.com/asterisk/asterisk/blob/master/configs/samples/modules.conf.sample).

The integration harness verifies that all five excluded modules are absent. Its idle listener parser still permits only the configured private UDP SIP address and port 5060, rejects malformed records, missing bindings, TCP, IPv6, wildcard addresses and extra UDP ports, and reports only protocol, bind scope and numeric local port. Regression fixtures exercise one allowed and seven rejected cases without an Asterisk process. This is not an exception for a wildcard bind or an expansion of the permitted ports. Active media tests and the instructor acceptance gates remain unchanged.

Status: corrective source change pending new matrix results. Do not record T1–T8 as passed or approve AST-102 until the corresponding live evidence exists.

## Protected resolver socket remediation — 8 December 2026

[Workflow 47784485580](https://github.com/skunkworks-academy/labs-guides/actions/runs/47784485580), head `3c7ac88b46497fa92596d2ee4ee1399f14133dad`: all three jobs passed source integrity, build, namespace isolation, CLI and PJSIP readiness and excluded-module checks. The SIP binding was present but each job observed two changing wildcard UDP ports: baseline A 51192/53415, baseline B 50599/43656, compatibility 33340/45373. All three failed before registration; cleanup passed. Earlier DUNDi remediation alone was insufficient.

The pattern is consistent with the upstream [Asterisk DNS client socket report ASTERISK-25481](https://issues-archive.asterisk.org/ASTERISK-25481) and [PJPROJECT resolver implementation](https://github.com/pjsip/pjproject/blob/48f3723d7199e6ea3259810020f82a08dd900f4b/pjlib-util/src/pjlib-util/resolver.c). The prior logs did not identify the exact module or file descriptors. Do not label arbitrary wildcard sockets as trusted DNS services.

The corrected runtime installs an inet nftables firewall exclusively inside the disposable PBX network namespace before Asterisk starts. Both ingress and egress default to drop. IPv4 traffic is permitted only between the PBX and assigned synthetic clients on SIP and the designated RTP/RTCP ranges. No DNS access, arbitrary UDP, TCP, IPv6, public or provider traffic is allowed. The harness verifies IPv6 has no assigned addresses or routes, verifies default-deny chain policies, and checks socket process ownership as the unprivileged Asterisk account. At most two wildcard UDP sockets within the observed kernel ephemeral range can be classified as protected candidates, across both address families. All other unexpected sockets still fail. IPv6 candidates are also probed through IPv4 to cover dual-stack binds. Neither candidate classification nor process ownership alone is sufficient for acceptance.

From each of the three synthetic client addresses, send one isolated UDP probe to each candidate port and fixed disallowed service ports; require the PBX ingress firewall drop counter to increase for each probe. Verify a separate disallowed DNS egress probe increases the output drop counter. No raw packet traces or credentials are uploaded. The firewall rules never modify the host namespace. Tests must also prove normal registration and media work with the firewall active. This replaces the earlier assumption that an idle process must have exactly one socket; it does not permit extra reachable ports.

Status: code correction committed for review; actual firewall and call results require a new matrix run. This change does not alter learner scoring or approve a hosted learner environment. Instructor acceptance still requires real lab-network verification and observed calls.
