// Film the live app for each "live" segment of script.json, for exactly as long as its
// narration, with facility names and IDs masked. Run voice.mjs first, and the app at BASE.
// Usage: node record.mjs [build folder]
// Writes live/<id>/*.jpg with frames.json, and gallery screenshots in gallery/.
import { mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { launch } from "./chrome.mjs";
import { LEAD, length } from "./timing.mjs";

const build = process.argv[2] ?? "../../build-video";
const BASE = process.env.BASE ?? "http://127.0.0.1:8000";
const DEMO_PAIR = 48035;
const durations = JSON.parse(readFileSync(`${build}/voice/durations.json`, "utf8"));
const mask = readFileSync(new URL("mask.js", import.meta.url), "utf8");
const sleep = (s) => new Promise((r) => setTimeout(r, s * 1000));

const browser = await launch();
const context = browser.defaultBrowserContext();
await context.overridePermissions(BASE, ["clipboard-read", "clipboard-write", "clipboard-sanitized-write"]);
const page = await browser.newPage();
await page.evaluateOnNewDocument(mask);
// 1440x810 CSS pixels, filmed at 1920x1080.
await page.setViewport({ width: 1440, height: 810, deviceScaleFactor: 4 / 3 });
const cdp = await page.createCDPSession();
mkdirSync(`${build}/gallery`, { recursive: true });

const shot = (name) => page.screenshot({ path: `${build}/gallery/${name}.jpg`, type: "jpeg", quality: 90 });
const scrollTo = (selector, offset = 90) => page.evaluate((sel, off) => {
  const el = typeof sel === "string" && sel.startsWith("text:")
    ? [...document.querySelectorAll("h2")].find((h) => h.textContent.includes(sel.slice(5)))
    : document.querySelector(sel);
  window.scrollTo({ top: el.getBoundingClientRect().top + window.scrollY - off, behavior: "smooth" });
}, selector, offset);
const click = (selector) => page.click(selector);
const clickText = (selector, text) => page.evaluate((sel, t) => {
  [...document.querySelectorAll(sel)].find((el) => el.textContent.trim().startsWith(t)).click();
}, selector, text);

// What happens in each live segment. `at` is a share of the narration, from its start.
const plans = {
  hero: {
    before: async () => {
      await cdp.send("Animation.enable");
      await cdp.send("Animation.setPlaybackRate", { playbackRate: 0 });
      await page.goto(`${BASE}/`, { waitUntil: "networkidle0" });
      await page.evaluate(() => document.fonts.ready);
    },
    steps: [
      { at: -LEAD + 0.05, run: () => cdp.send("Animation.setPlaybackRate", { playbackRate: 1 }) },
      { at: 0.6, run: () => shot("02-overview") },
    ],
  },
  map: {
    steps: [
      { at: 0.0, run: () => scrollTo(".routes", 76) },
      { at: 0.22, run: () => shot("03-map") },
      { at: 0.38, run: () => clickText(".filters button", "No receipt") },
      { at: 0.68, run: () => click(".route-pick") },
      { at: 0.92, run: () => shot("04-route") },
    ],
  },
  pair: {
    before: async () => {
      await page.goto(`${BASE}/pair/${DEMO_PAIR}`, { waitUntil: "networkidle0" });
      await page.evaluate(() => window.scrollTo(0, 0));
    },
    steps: [
      { at: 0.5, run: () => page.evaluate(() => window.scrollBy({ top: 230, behavior: "smooth" })) },
      { at: 0.8, run: () => shot("05-pair") },
    ],
  },
  letter: {
    before: () => page.evaluate(() => window.scrollTo({ top: 0, behavior: "smooth" })),
    steps: [
      { at: 0.02, run: () => clickText("button", "Draft inquiry") },
      { at: 0.55, run: () => shot("06-inquiry") },
      { at: 0.7, run: () => clickText("button", "Copy draft") },
    ],
  },
  method: {
    before: () => page.goto(`${BASE}/method`, { waitUntil: "networkidle0" }),
    steps: [
      { at: 0.3, run: () => shot("07-method") },
      { at: 0.72, run: () => scrollTo("text:Planted reporting errors", 110) },
      { at: 0.95, run: () => shot("08-planted") },
    ],
  },
};

const segments = JSON.parse(readFileSync(new URL("script.json", import.meta.url), "utf8")).filter((s) => s.live);
for (const s of segments) {
  const plan = plans[s.live];
  const total = length(durations[s.id]);
  const dir = `${build}/live/${s.id}`;
  rmSync(dir, { recursive: true, force: true });
  mkdirSync(dir, { recursive: true });
  await plan.before?.();
  await sleep(0.4);

  const frames = [];
  let first;
  const onFrame = async ({ data, metadata, sessionId }) => {
    first ??= metadata.timestamp;
    const file = `${String(frames.length).padStart(6, "0")}.jpg`;
    writeFileSync(`${dir}/${file}`, Buffer.from(data, "base64"));
    frames.push({ file, t: metadata.timestamp - first });
    await cdp.send("Page.screencastFrameAck", { sessionId }).catch(() => {});
  };
  cdp.on("Page.screencastFrame", onFrame);
  await cdp.send("Page.startScreencast", { format: "jpeg", quality: 92, maxWidth: 1920, maxHeight: 1080 });
  // Nudge one frame out of a still page, so the clock starts now.
  await page.evaluate(() => { document.body.style.outline = "0 solid transparent"; });
  while (first === undefined) await sleep(0.02);
  const startedAt = Date.now() / 1000;
  const now = () => Date.now() / 1000 - startedAt;

  for (const step of plan.steps) {
    const when = LEAD + step.at * durations[s.id];
    if (when > now()) await sleep(when - now());
    await step.run();
  }
  if (total > now()) await sleep(total - now());
  await cdp.send("Page.stopScreencast");
  cdp.off("Page.screencastFrame", onFrame);
  writeFileSync(`${dir}/frames.json`, JSON.stringify({ length: total, frames }));
  console.log(`${s.id}: ${frames.length} frames over ${total.toFixed(1)} s`);
}
await browser.close();
