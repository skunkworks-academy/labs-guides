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
