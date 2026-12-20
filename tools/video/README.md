# The demo video

These scripts make `build-video/both-ends-demo.mp4`: slides, live recordings of the app, a spoken
narration and burned-in captions. The words are in [script.json](script.json). Facility names
and EPA IDs are masked on screen by [mask.js](mask.js); the app itself is unchanged.

You need a Mac with Google Chrome, ffmpeg and the "Ava (Premium)" voice (System Settings,
Accessibility, Spoken Content), and the app running on `localhost:8000` (`make run`). Then:

```sh
npm ci
node voice.mjs           # narration, and how long each line takes
node render-slides.mjs   # slides.html to build-video/slides/*.png
node record.mjs          # each live segment, filmed for exactly its narration
node assemble.mjs        # build-video/both-ends-demo.mp4 and captions.srt
```

Set `BASE` to film another copy of the app, for example the deployed one.
