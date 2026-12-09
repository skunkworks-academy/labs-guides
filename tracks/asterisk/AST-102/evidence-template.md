# AST-102 Evidence Template

## Learner details

| Field | Value |
|---|---|
| Learner pseudonym | |
| Date/time and lab ID | AST-102 |
| Instructor / sandbox reference (pseudonymous) | |
| Asterisk version and build source | |
| Authenticated manifest result | |
| Build performed by learner? | |

## Isolation and preflight

Record assigned private subnet (redact if required), no-public-IP/egress/tenant-isolation attestation, allowed ports and instructor sign-off. Record listener check and disabled management interface evidence. Confirm unique generated secrets without reproducing them.

## Configuration evidence

Provide redacted endpoint/transport/AoR mapping and the internal dial-plan excerpt; replace password lines with [REDACTED]. Record core version, module, transport, endpoints, contacts and dial-plan observations. Do not include passwords, raw SIP traces or real identifiers.

## Runtime validation

| Test | Expected | Actual result | Pass/Fail/Not run | Evidence reference |
|---|---|---|---|---|
| T1 | Three contacts | | | |
| T2 | 1000 to 1001, two-way audio | | | |
| T3 | 1001 to 1002, two-way audio | | | |
| T4 | 1002 to 1000, two-way audio | | | |
| T5 | 9999 and 12345 rejected | | | |
| T6 | Unregistered destination not connected; restored | | | |
| T7 | Bad authentication, no contact; restored | | | |
| T8 | No-answer timeout and no forwarding | | | |

## Independent diagnosis

Record symptom, baseline, hypothesis, CLI evidence, root cause, one targeted change, failed-test retest, positive regression and result.

## Cleanup

| Check | Result / instructor confirmation |
|---|---|
| PBX stopped | |
| Softphones closed and credentials revoked | |
| Generated secrets removed; private evidence redacted | |
| VM/client state destroyed or reverted | |

## Instructor marking

| Criterion | Maximum | Awarded | Evidence / remediation |
|---|---:|---:|---|
| Installation | 15 | | |
| Isolation | 20 | | |
| Configuration | 20 | | |
| Runtime | 25 | | |
| Diagnosis | 15 | | |
| Evidence / cleanup | 5 | | |
| Total | 100 | | |

Mandatory gate (isolation, credential hygiene, positive audio, negative authentication and rejection, cleanup): Pass / Fail / Not demonstrated.

Decision: Pass / Reassess / Not demonstrated. Do not submit this template to a public issue.
