// Build the demo video from script.json, the narration, the slides and the live recordings.
// Usage: node assemble.mjs [build folder]. Run voice.mjs, render-slides.mjs and record.mjs first.
// Writes both-ends-demo.mp4, and captions.srt for YouTube.
import { execFileSync } from "node:child_process";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { LEAD, length } from "./timing.mjs";

const build = process.argv[2] ?? "../../build-video";
const FPS = 30;
const CAPTION_CHARS = 58;

const segments = JSON.parse(readFileSync(new URL("script.json", import.meta.url), "utf8"));
const durations = JSON.parse(readFileSync(`${build}/voice/durations.json`, "utf8"));
const run = (cmd, args) => execFileSync(cmd, args, { stdio: ["ignore", "pipe", "inherit"] }).toString();
const ffmpeg = (args) => run("ffmpeg", ["-v", "error", "-y", ...args]);
const x264 = ["-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p", "-r", String(FPS)];
mkdirSync(`${build}/segments`, { recursive: true });

// 1. Where each segment sits on the timeline.
let clock = 0;
for (const s of segments) {
  s.spoken = durations[s.id];
  s.length = length(s.spoken);
  s.start = clock;
  s.voiceAt = clock + LEAD;
  clock += s.length;
}
const total = clock;

// 2. One piece of picture per segment: a still slide, or a recording at a steady frame rate.
for (const s of segments) {
  const out = `${build}/segments/${s.id}.mp4`;
  if (s.slide) {
    ffmpeg(["-loop", "1", "-t", s.length.toFixed(3), "-i", `${build}/slides/${s.slide}.png`, ...x264, out]);
    continue;
  }
  const dir = `${build}/live/${s.id}`;
  const { frames } = JSON.parse(readFileSync(`${dir}/frames.json`, "utf8"));
  const list = frames.map((f, i) => {
    const next = i + 1 < frames.length ? frames[i + 1].t : s.length;
    return `file '${f.file}'\nduration ${Math.max(next - f.t, 0.001).toFixed(4)}`;
  });
  writeFileSync(`${dir}/frames.txt`, `${list.join("\n")}\nfile '${frames.at(-1).file}'\n`);
  // The app is framed a little smaller, leaving a band below it for the captions.
  ffmpeg(["-f", "concat", "-safe", "0", "-i", `${dir}/frames.txt`,
    "-vf", `fps=${FPS},scale=1728:972:flags=lanczos,pad=1920:1080:96:14:color=0x0c1d23`,
    "-t", s.length.toFixed(3), ...x264, out]);
}
writeFileSync(`${build}/segments/list.txt`, segments.map((s) => `file '${s.id}.mp4'`).join("\n") + "\n");
ffmpeg(["-f", "concat", "-safe", "0", "-i", `${build}/segments/list.txt`, "-c", "copy", `${build}/picture.mp4`]);

// 3. The narration, each line at its place.
const inputs = segments.flatMap((s) => ["-i", `${build}/voice/${s.id}.aiff`]);
const delays = segments.map((s, i) => `[${i}]adelay=${Math.round(s.voiceAt * 1000)}:all=1[a${i}]`);
const mix = `${segments.map((_, i) => `[a${i}]`).join("")}amix=inputs=${segments.length}:normalize=0,apad=whole_dur=${total.toFixed(3)}`;
ffmpeg([...inputs, "-filter_complex", `${delays.join(";")};${mix}`, "-c:a", "aac", "-b:a", "192k", `${build}/voice.m4a`]);

// 4. Captions: short lines, timed by their share of each line's narration.
function lines(text) {
  const out = [];
  let line = "";
  for (const word of text.split(/\s+/)) {
    if (line && (line.length + 1 + word.length > CAPTION_CHARS || /[.?!]$/.test(line) || (/[,:;]$/.test(line) && line.length > 30))) {
      out.push(line);
      line = word;
    } else {
      line = line ? `${line} ${word}` : word;
    }
  }
  return [...out, line];
}
const cues = segments.flatMap((s) => {
  const parts = lines(s.say);
  const chars = parts.reduce((n, p) => n + p.length, 0);
  let at = s.voiceAt;
  return parts.map((text) => {
    const end = at + (s.spoken * text.length) / chars;
    const cue = { start: at, end, text };
    at = end;
    return cue;
  });
});
const stamp = (t, sep) => {
  const ms = Math.round(t * 1000);
  const pad = (n, w = 2) => String(n).padStart(w, "0");
  const h = Math.floor(ms / 3600000), m = Math.floor(ms / 60000) % 60, sec = Math.floor(ms / 1000) % 60;
  return sep === "." ? `${h}:${pad(m)}:${pad(sec)}.${pad(Math.floor((ms % 1000) / 10))}`
                     : `${pad(h)}:${pad(m)}:${pad(sec)},${pad(ms % 1000, 3)}`;
};
writeFileSync(`${build}/captions.srt`, cues.map((c, i) => `${i + 1}\n${stamp(c.start, ",")} --> ${stamp(c.end, ",")}\n${c.text}\n`).join("\n"));
writeFileSync(`${build}/captions.ass`, `[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Caption,Avenir Next,40,&H00ECEFE9,&H00ECEFE9,&H1A231D0C,&H1A231D0C,0,0,0,0,100,100,0,0,3,10,0,2,60,60,24,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
${cues.map((c) => `Dialogue: 0,${stamp(c.start, ".")},${stamp(c.end, ".")},Caption,,0,0,0,,${c.text}`).join("\n")}
`);

// 5. Picture, voice and captions together.
ffmpeg(["-i", `${build}/picture.mp4`, "-i", `${build}/voice.m4a`, "-vf", `ass=${build}/captions.ass`,
  "-af", "loudnorm=I=-16:TP=-1.5", "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p",
  "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", "-shortest", `${build}/both-ends-demo.mp4`]);
console.log(`${build}/both-ends-demo.mp4: ${total.toFixed(1)} s`);
