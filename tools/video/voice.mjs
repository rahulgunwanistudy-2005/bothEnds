// Speak every line of script.json and record how long each takes.
// Usage: node voice.mjs [build folder]. Writes voice/*.aiff and voice/durations.json.
import { execFileSync } from "node:child_process";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";

const build = process.argv[2] ?? "../../build-video";
const VOICE = "Ava (Premium)";
const RATE = "178"; // words a minute

// Spell out what the voice would otherwise read as words.
export const spoken = (text) => text.replace(/\bEPA\b/g, "E P A").replace(/\bIDs\b/g, "I Ds");

const segments = JSON.parse(readFileSync(new URL("script.json", import.meta.url), "utf8"));
const run = (cmd, args) => execFileSync(cmd, args, { stdio: ["ignore", "pipe", "inherit"] }).toString();
mkdirSync(`${build}/voice`, { recursive: true });
const durations = {};
for (const s of segments) {
  const file = `${build}/voice/${s.id}.aiff`;
  run("say", ["-v", VOICE, "-r", RATE, "-o", file, spoken(s.say)]);
  durations[s.id] = Number(run("ffprobe", ["-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", file]));
  console.log(`${s.id}: ${durations[s.id].toFixed(1)} s`);
}
writeFileSync(`${build}/voice/durations.json`, JSON.stringify(durations, null, 1));
