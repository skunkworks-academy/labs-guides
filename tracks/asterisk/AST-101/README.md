# AST-101: Asterisk PBX Foundations Lab

## Lab status

| Attribute | Value |
|---|---|
| Status | Available as guided design exercise; live calls not required |
| Level | Beginner |
| Duration | 90 minutes |
| Track | VoIP & PBX |
| Provider | Skunkworks Academy |

## Lab purpose

Model a small internal PBX before deploying it. This independent assessment evaluates design and interpretation, not installation or live call execution. AST-102 supplies the subsequent live runtime.

## Learning objectives

1. Explain how a PBX routes internal calls.
2. Distinguish dialled extensions, PJSIP endpoints, authentication objects and addresses of record (AoRs).
3. Interpret a dial-plan context, priorities and Dial applications.
4. Define and reason about positive and negative test cases.
5. Submit technical evidence and identify isolation risks.

## Scenario

| User | Extension | PJSIP endpoint / registration username | Purpose |
|---|---:|---:|---|
| Reception | 1000 | 1000 | Internal reception |
| Instructor Desk | 1001 | 1001 | Instructor support |
| Lab Support | 1002 | 1002 | Learner support |

The numeric endpoint identifiers are a deliberate naming convention shared with AST-102, not a requirement that every extension must equal an endpoint name.

## Prerequisites and environment

Basic IP networking, Linux CLI and text editing. A Markdown editor or accessible text document is sufficient. No PBX, SIP trunk, public network, credentials or live calls are necessary. No runtime or registration is implied by the sample dial plan.

## Estimated timing

| Section | Minutes |
|---|---:|
| Orientation | 10 |
| PBX concepts | 10 |
| Extension design | 15 |
| Dial-plan logic | 25 |
| Validation | 15 |
| Evidence submission | 15 |
| Total | 90 |

## Task 1: Understand the requirement

Explain what problem the PBX solves, why short numbers are useful, how a user differs from an endpoint and extension, and why Lab Support needs its own route.

## Task 2: Create the extension inventory

Use the scenario to create the following inventory in your evidence:

| Extension | Display name | Department | Call purpose | Priority |
|---:|---|---|---|---|
| 1000 | Reception | Front Desk | Internal contact | Critical |
| 1001 | Instructor Desk | Training | Instructor support | Normal |
| 1002 | Lab Support | Technical Support | Learner support | Support |

## Task 3: Define dial-plan behaviour

~~~text
Caller dials extension -> PBX evaluates context -> PBX selects route
-> endpoint rings if reachable -> call is answered or times out
~~~

Explain how exact routes take precedence over a four-digit fallback and what happens when a destination has no registered contact.

## Task 4: Draft sample configuration logic

~~~ini
[internal]
exten => 1000,1,Dial(PJSIP/1000,20)
 same => n,Hangup()
exten => 1001,1,Dial(PJSIP/1001,20)
 same => n,Hangup()
exten => 1002,1,Dial(PJSIP/1002,20)
 same => n,Hangup()
exten => _XXXX,1,Hangup(1)
~~~

This is a dial-plan excerpt only. The referenced endpoints must be configured and authenticated in the live lab. Hangup explicitly terminates routes; the fallback rejects unassigned four-digit numbers without forwarding to a trunk. Numbers of other lengths without a match are rejected by Asterisk.

Explain the context, extension, priority, PJSIP channel, 20-second ring timeout, explicit Hangup, and fallback.

## Task 5: Validate expected routing

Complete a design trace. Record the rule used, predicted outcome and whether it matches the scenario. Do not report a prediction as an observed call.

| Test | Dialled number | Expected result | Design trace / verdict |
|---|---:|---|---|
| 1 | 1000 | Reception rings if registered | |
| 2 | 1001 | Instructor Desk rings if registered | |
| 3 | 1002 | Lab Support rings if registered | |
| 4 | 9999 | Four-digit fallback rejects call | |
| 5 | 12345 | No configured route | |

## Evidence submission

Submit the completed [evidence template](evidence-template.md): extension inventory, conceptual call flow, interpreted dial-plan excerpt, five design traces and a risk reflection. Use synthetic identifiers only, never credentials or real customer data.

## Instructor review rubric

| Criterion | Points | Evidence for full credit |
|---|---:|---|
| Extension inventory accuracy | 20 | All three unique numbers, identities and purposes correctly mapped |
| Dial-plan understanding | 30 | Context, exact match, PJSIP target, priority, timeout and termination accurately explained |
| Validation quality | 25 | Five accurate, reasoned design traces; explicitly labelled predictions |
| Operational awareness | 15 | Explains at least one material risk and an appropriate isolation control |
| Presentation and clarity | 10 | Complete, legible, individually attributable evidence |
| Total | 100 | |

For each criterion award full points if complete and correct, half points if materially incomplete but demonstrates the concept, zero if absent or incorrect. Suggested pass threshold: 75/100; instructor confirms against Academy policy. Reassess failed criteria independently. No points for invented runtime evidence. See [instructor notes](instructor-notes.md).

## Optional practice

Add hypothetical extension 1003 for Security Desk, revise the mapping and trace. Optional and ungraded; not a cumulative assessment.

## Cleanup

Close the design exercise. No live infrastructure was created.

## Submission format

Markdown, accessible PDF, or approved private LMS evidence upload. Suggested filename: AST-101-evidence-learner-id.md. Do not post learner information to a public GitHub issue.

## Badge mapping

Asterisk PBX Foundations (Academy internal learning achievement; no claim of vendor certification).

## Next lab

[AST-102: Installing and Configuring Asterisk](../AST-102/README.md) — separate assessment using a fresh, isolated VM and supplied starting materials. Draft until runtime acceptance.

## References

- [PJSIP configuration sections](https://docs.asterisk.org/Configuration/Channel-Drivers/SIP/Configuring-res_pjsip/PJSIP-Configuration-Sections-and-Relationships/)
- [Dial-plan pattern matching](https://docs.asterisk.org/Configuration/Dialplan/Pattern-Matching/)
