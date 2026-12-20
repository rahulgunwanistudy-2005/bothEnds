// Render each slide in slides.html to a 1920x1080 PNG, and the 1200x800 thumbnail.
// Usage: node render-slides.mjs [output folder]
import { mkdirSync } from "node:fs";
import { launch } from "./chrome.mjs";

const out = process.argv[2] ?? "../../build-video/slides";
const ids = ["title", "twice", "how", "limits", "end"];
const url = new URL("slides.html", import.meta.url).href;

mkdirSync(out, { recursive: true });
const browser = await launch();
const page = await browser.newPage();
for (const id of [...ids, "thumb"]) {
  await page.setViewport(id === "thumb" ? { width: 1200, height: 800 } : { width: 1920, height: 1080 });
  await page.goto(`${url}#${id}`);
  await page.evaluate(() => document.fonts.ready);
  await page.screenshot({ path: `${out}/${id}.png` });
  console.log(`${out}/${id}.png`);
}
await browser.close();
