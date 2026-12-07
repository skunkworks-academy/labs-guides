# AST-101 Instructor Notes

## Facilitation guidance

90-minute, design-only lab. Explain concepts visually before asking learners to trace rules. Provide accessible text equivalents. Use synthetic IDs, independent evidence, and a fresh scenario per reassessment. Do not require AST-102 infrastructure.

## Key teaching points

- An extension is a dialled number; a PJSIP endpoint is a configuration profile, with authentication and an AoR/contact mapping to a device.
- Exact extension matches precede the four-digit fallback; explicit Hangup prevents unintended fallthrough.
- A registered contact is a precondition for ringing; a prediction is not an observed call.
- No PSTN route or public exposure is needed for this exercise.

## Discussion questions

Why must extension numbers be unique? What separates authentication from dial-plan authorisation? Why should a lab have no public SIP exposure? How would you prove an actual call later?

## Common learner mistakes

| Mistake | Coaching response |
|---|---|
| Confusing extension with endpoint | Trace number to endpoint to AoR/contact |
| Treating a prediction as a live result | Mark the validation column as design evidence |
| Missing termination or fallback | Compare exact and unmatched four-digit cases |
| Claiming external routing | Explain the isolated, internal-only scope |

## Marking and feedback

Use the 20/30/25/15/10-point rubric in the guide. Full/half/zero per criterion; record evidence references and remediation. Suggested pass 75/100, subject to Academy approval. Assess individually, with a separate reassessment if needed. Do not score optional practice or require a subsequent lab.

## Recommended next step

AST-102 is an independent assessment; provide its own starting materials to all learners. Do not make passing AST-101 a technical dependency.
