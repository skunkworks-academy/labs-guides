# Skunkworks Academy Lab Guides

Learner-facing lab guides, instructor notes and reusable templates.

## Available guides

| Lab ID | Title | Track | Status |
|---|---|---|---|
| AST-101 | [Asterisk PBX Foundations Lab](tracks/asterisk/AST-101/README.md) | VoIP & PBX | Available (design exercise) |
| AST-102 | [Installing and Configuring Asterisk](tracks/asterisk/AST-102/README.md) | VoIP & PBX | Draft — runtime acceptance pending |
| LNX-101 | Linux Command Line Fundamentals Lab | Linux | Draft |
| CLD-101 | Cloud Sandbox Orientation | Cloud | Draft |

## Repository structure

Each lab has a learner guide, independent evidence template and instructor notes. AST-102 additionally includes a local configuration generator and test.

## Validation

~~~bash
node scripts/validate-guides.mjs
bash scripts/test-ast-102-config.sh
~~~

Static checks do not demonstrate live registration, calls, media or sandbox provisioning.
