#!/usr/bin/env node
"use strict";
// npx @el4cteo/godot-skills [--agent claude|agents|codex|opencode|gemini|copilot|cursor|all]
//                           [--project DIR] [--skills a,b] [--uninstall]
// Copies the skills (no symlinks) so they survive the npx cache being cleaned.
const { spawnSync } = require("child_process");
const path = require("path");

const root = path.join(__dirname, "..");
const args = process.argv.slice(2);
if (args.includes("-h") || args.includes("--help")) {
  console.log(
    "Usage: godot-skills [--agent <name>[,<name>]]... [--project DIR] [--skills a,b] [--uninstall]\n" +
      "Agents: claude, agents, codex, opencode, gemini, copilot, cursor, all (default: claude + agents)"
  );
  process.exit(0);
}

const agents = [];
let project = "", skills = "", uninstall = false;
for (let i = 0; i < args.length; i++) {
  const a = args[i];
  if (a === "--agent") agents.push(...String(args[++i] || "").split(",").filter(Boolean));
  else if (a === "--project") project = args[++i] || "";
  else if (a === "--skills") skills = args[++i] || "";
  else if (a === "--uninstall") uninstall = true;
  else { console.error("unknown arg " + a); process.exit(1); }
}

let res;
if (process.platform === "win32") {
  const ps = ["-NoProfile", "-ExecutionPolicy", "Bypass", "-File", path.join(root, "install", "install.ps1")];
  if (agents.length) ps.push("-Agent", agents.join(","));
  if (project) ps.push("-Project", project);
  if (skills) ps.push("-Skills", skills);
  if (uninstall) ps.push("-Uninstall");
  res = spawnSync("powershell.exe", ps, { stdio: "inherit" });
} else {
  const sh = [path.join(root, "install", "install.sh"), "--copy"];
  for (const a of agents) sh.push("--agent", a);
  if (project) sh.push("--project", project);
  if (skills) sh.push("--skills", skills);
  if (uninstall) sh.push("--uninstall");
  res = spawnSync("bash", sh, { stdio: "inherit" });
}
process.exit(res.status === null ? 1 : res.status);
