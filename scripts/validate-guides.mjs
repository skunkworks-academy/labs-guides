import { existsSync, readFileSync } from "node:fs";

const required = {
  "README.md": ["AST-101", "AST-102"],
  "tracks/asterisk/AST-101/README.md": ["AST-101: Asterisk PBX Foundations Lab", "Learning objectives", "Scenario", "Evidence submission", "Instructor review rubric", "Badge mapping", "Next lab"],
  "tracks/asterisk/AST-101/evidence-template.md": ["AST-101 Evidence Template", "Learner details", "Extension inventory", "Validation table", "Reflection"],
  "tracks/asterisk/AST-101/instructor-notes.md": ["AST-101 Instructor Notes", "Facilitation guidance", "Key teaching points", "Discussion questions", "Common learner mistakes"],
  "tracks/asterisk/AST-102/README.md": ["AST-102: Installing and Configuring Asterisk", "Learning objectives", "Scenario", "Isolated runtime requirements", "Evidence submission", "Instructor review rubric", "Badge mapping", "Next lab", "Draft", "T8", "generate-config.sh"],
  "tracks/asterisk/AST-102/evidence-template.md": ["AST-102 Evidence Template", "Learner details", "Runtime validation", "Independent diagnosis", "Cleanup"],
  "tracks/asterisk/AST-102/instructor-notes.md": ["AST-102 Instructor Notes", "Facilitation guidance", "Runtime acceptance gate", "Fault cards", "Marking"],
  "tracks/asterisk/AST-102/generate-config.sh": ["auth_type=digest", "context=internal", "max_contacts=1", "enabled=no"],
  "scripts/test-ast-102-config.sh": ["AST-102 static configuration tests passed"],
};
const errors = [];
for (const [file, terms] of Object.entries(required)) {
  if (!existsSync(file)) { errors.push("Missing: " + file); continue; }
  const content = readFileSync(file, "utf8");
  for (const term of terms) if (!content.includes(term)) errors.push(file + " missing " + term);
  if (file.endsWith(".md")) {
    if (content.startsWith("\uFEFF")) errors.push(file + " contains BOM");
    let fence = null;
    let rubric = false;
    let sum = 0;
    let total = false;
    const lines = content.split(/\r?\n/);
    for (let i = 0; i < lines.length; i++) {
      const line = lines[i];
      const f = line.match(/^\s*(~{3,}|\x60{3,})(.*)$/);
      if (f) {
        if (!fence) fence = f[1];
        else if (f[1][0] === fence[0] && f[1].length >= fence.length && !f[2].trim()) fence = null;
        continue;
      }
      if (fence) continue;
      if (/^## /.test(line)) rubric = line === "## Instructor review rubric";
      if (rubric && line.startsWith("|")) {
        const cells = line.slice(1,-1).split("|").map(x=>x.trim());
        if (cells[0] === "Total") { total = cells[1] === "100"; }
        else if (/^\d+$/.test(cells[1])) sum += Number(cells[1]);
      }
      if (line.startsWith("|") && (i === 0 || !lines[i-1].startsWith("|"))) {
        const sep = lines[i+1] ?? "";
        const cells = line.slice(1,-1).split("|").length;
        if (!sep.startsWith("|") || !sep.slice(1,-1).split("|").every(x=>/^\s*:?-{3,}:?\s*$/.test(x)) || sep.slice(1,-1).split("|").length !== cells) errors.push(file + " malformed table at " + (i+1));
        for (let j=i+2; j<lines.length && lines[j].startsWith("|"); j++) if (lines[j].slice(1,-1).split("|").length !== cells) errors.push(file + " mismatched table columns at " + (j+1));
      }
    }
    if (fence) errors.push(file + " unclosed code fence");
    if (file.match(/AST-10[12]\/README\.md$/) && (sum !== 100 || !total)) errors.push(file + " rubric must total 100");
  }
  if (/\bDial\(SIP\/|auth_type=userpass|type=friend/.test(content)) errors.push(file + " contains legacy configuration syntax");
}
if (errors.length) { console.error(errors.join("\n")); process.exit(1); }
console.log("Lab guide validation passed. Validated " + Object.keys(required).length + " files.");
