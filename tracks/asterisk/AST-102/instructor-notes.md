# AST-102 Instructor Notes

## Facilitation guidance

150-minute independent live practical; reserve extra build time or split into supervised blocks. Provide fresh VM and scenario regardless of previous lab result. Walk learners through SIP signalling versus RTP media, then allow individual configuration, call tests and diagnosis. Provide accessible text, keyboard-operable consoles and audio accommodations; for a learner unable to hear, use an instructor-verified two-way synthetic media signal and observed media evidence without recording personal speech.

## Runtime acceptance gate (not yet executed)

| Gate | Required evidence |
|---|---|
| Version / security | Approved exact 22.x build with upstream provenance and current security-advisory review; 24.x compatibility separately tested |
| Host | Clean Ubuntu 24.04 image, build prerequisites and bundled sources staged; VM sizing and permissions verified |
| Isolation | Separate private subnet for each learner; no public SIP/RTP, trunks or runtime Internet; cross-learner denial verified from controlled test clients; IPv6 restrictions |
| Startup | Non-root PBX, only authorised listeners, disabled HTTP/ARI/AMI, module and dial-plan checks |
| Functional | Three contacts, all T1–T8, two-way media, clear channels; fault injected and restored |
| Reset | Destruction/reversion of VM and softphone state; no credential retention; repeat on a second clean instance |

Do not advertise as an available live lab until all gates have recorded evidence. Static template checks are not runtime tests. If infrastructure or dependency staging fails, stop, record blocker and reschedule the practical; do not mark live outcomes as achieved.

## Key teaching points

The endpoint profile references an auth object and AoR. A registration binds a contact to the AoR. Matching numbers are a convention, not identity equivalence. SIP signalling success is insufficient to prove RTP audio. Changes to transport normally require restart. Exact rules and explicit hangups avoid accidental pattern fallthrough. UDP and plain RTP are isolated training-only choices.

## Fault cards (select one per learner)

| Fault | Expected symptom | Instructor recovery |
|---|---|---|
| Wrong softphone password | No successful registration/contact | Restore the local matching random credential; re-register |
| Endpoint context deliberately changed to an unused context | Registration succeeds; internal dial fails | Restore context=internal; pjsip reload |
| Disjoint codec sets (e.g. allow alaw only on one side, disable ulaw there while client allows ulaw only) | Call setup/media negotiation fails | Restore common ulaw; pjsip reload |

Snapshot before injection. Do not weaken authentication, open public ports, use real trunks or manipulate other learners' environments. Verify restoration and regression. If contact expiry delays an unregister test, explicitly unregister and wait until the contact is absent; do not infer absence from a closed client.

## Marking

Use 15/20/20/25/15/5-point rubric from the guide. Score full/half/zero per criterion with evidence reference; threshold 75 proposed, not approved. Mandatory safety and media/negative-test gates override score. Record accommodations and reassess failed criteria with a new independent run. No shared credentials or invented evidence.

## Instructor release checklist

Confirm patch and advisories; execute static script tests and two clean runtime passes; validate learner timing, mobile/keyboard evidence workflow, isolated network denial and teardown; obtain Academy owner approval. Keep this guide in draft until then. No public publication or provisioning is authorised by this change.

## Automated runtime review

See the [automated runtime acceptance contract](runtime-acceptance.md) for the PR-only synthetic integration matrix, evidence limitations and current instructor gates. CI is not learner evidence and cannot change the draft status automatically.
