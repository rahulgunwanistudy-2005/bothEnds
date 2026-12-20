# Devpost entry

Deadline: Monday 21 December 2026, 12:00 am EST (10:30 IST). Aim to submit by 09:00 IST.

Everything below is ready to paste into Devpost, in the order the form asks for it.

## Name

Both Ends: checking hazardous waste records from both ends

## Elevator pitch

Every U.S. hazardous waste shipment is reported twice, by the shipper and by the receiver. Both Ends lines up the two federal records nationally and shows where they never meet.

## Video

Upload `build-video/both-ends-demo.mp4` (2:36) to YouTube as a public video, with
`build-video/captions.srt` as its English captions, and paste the link. To make it again, see
[tools/video](../tools/video/README.md).

## Links

- Live app: https://both-ends.onrender.com
- Code: https://github.com/rahulgunwanistudy-2005/bothEnds

The live app runs on Render's free plan. After a quiet spell the first request can take up to a
minute while it wakes; after that pages load at once.

## About the project

Paste everything between the two lines.

---

**Both Ends compares the two federal records behind every hazardous waste shipment in the United
States, and shows where they do not meet.** In the 2025 national release, shippers reported
9,902,016 tons sent off site. Receivers confirm 4,107,965.5 tons of it within 10%. **4,319,438 tons
have no matching receipt on record.**

![The overview: the tons with no matching receipt, and how all shipped tons split](https://raw.githubusercontent.com/rahulgunwanistudy-2005/bothEnds/main/docs/media/gallery/02-overview.jpg)

### Inspiration

When a large generator ships hazardous waste, it files a GM form with the tons it sent and to
whom. The facility that takes the waste files a WR form with the tons it received and from whom.
Both forms go into the EPA Biennial Hazardous Waste Report and are public in RCRAInfo. They are
published as separate rows from separate filers, so a simple question has no easy answer: does
the receiver's record agree with the shipper's?

### What it does

- **Opens on the number.** Tons shipped, tons confirmed within 10%, and tons with no matching
  receipt on record, in one bar. Every figure links to the rows behind it.
- **A national route map.** The largest facility pairs, shipper to receiver. Confirmed routes stay
  quiet; a route with no matching receipt is drawn only halfway. Select one and both ends appear
  side by side.
- **Both records for one route.** The shipper's GM rows and the receiver's WR rows sit either side
  of a perforated seam, each cited by its original CSV file and record number.
- **Which end is likely wrong.** Where the records disagree, the model looks at each facility's
  other partners. If at least two agree on the same offset, it marks that end as a likely clerical
  slip, with the factor and, when it fits, the slip it matches: kilograms and pounds swapped,
  gallons and pounds swapped, pounds entered as tons. Otherwise it abstains.
- **A drafted inquiry.** One click fills an editable letter with both EPA IDs, the cycle, both
  totals and every federal row. Copy it or download it. Both Ends never sends it.
- **A method page you can check.** The reconciliation score, the EPA answer-key result row by row,
  the planted-error trials, the limits, and the command that rebuilds the release.

![A worked example: the receiver's end is marked as a likely clerical slip](https://raw.githubusercontent.com/rahulgunwanistudy-2005/bothEnds/main/docs/media/gallery/05-pair.jpg)
_The shipper reports 48,083.81 tons, the receiver 2,828.6. Across ten partners this receiver
records about one eighth of what they report sending, the signature of gallons and pounds
swapped. Names and IDs are masked in these images; the site shows the public records in full._

### How we built it

- **Join.** The engine joins federal off-site GM and WR rows on shipper ID, receiver ID and
  reporting cycle: 61,913 facility pairs from 768,817 rows in the Dec 13, 2026 RCRAInfo export.
- **Attribute.** A sparse L1 fit on the trade graph estimates a reporting offset per facility and
  side. One national fit was slow, so it is solved for each connected component on its own. A flag
  needs a factor beyond 10^0.2 either way and support from at least two partners.
- **Repair IDs carefully.** Mistyped EPA IDs are matched to known receivers only when one answer is
  clear; ties abstain. Reported IDs are never changed in the published data.
- **Precompute, then only read.** Everything is computed offline into Parquet. FastAPI serves it
  through DuckDB, and a SvelteKit static site with MapLibre runs on the same origin. No model runs
  when someone uses the site, and it needs no EPA connection or login.
- **Ship it as one container** on Render, with a health check, from a Dockerfile that builds the
  site and copies the release.

### Results

| | |
|---|---|
| two-sided pairs that agree within 10% | **62.52%** (31,262 of 50,003), clearing the 50% national gate |
| EPA answer key of mistyped IDs, against 538 national 2021 receiver IDs | **51 correct, 7 abstained, 0 wrong** of 58 |
| with EPA's known correct IDs added to the pool (542 IDs) | 55 correct, 3 abstained, 0 wrong |
| planted errors, facilities with two or more partners | **186 of 186** found, factor recovered every time, 0 false flags |
| planted errors, facilities with one partner | 114 trials, all abstained by design |
| facilities flagged in the 2025 release | 183 (179 shipper side, 4 receiver side), 31 matching a named unit slip |

The answer key is Appendix F, Attachment 1 of EPA's January 2025 National Capacity Assessment.
Every figure comes from a script or file in the repository.

### Challenges we ran into

- **Scale.** The starter engine worked on a three-state slice. Nationally, one fit over the whole
  trade graph was too slow, so it is solved component by component.
- **IDs at national scale.** With 538 candidate receivers instead of 112, more mistyped IDs have
  two plausible answers. The resolver abstains on those rather than guess, and still made no wrong
  call on the answer key.
- **Saying only what the data says.** A zero on the receiver's side can mean the receiver filed
  nothing in this release, filed for other partners only, or reported under another ID. The app
  says "no matching receipt on record", never more, and tells you which case it is.
- **Citations that survive a download.** Every row is cited by its original file name and its
  one-based CSV record number, so anyone can find it in the EPA export.

### Accomplishments that we're proud of

- A national result, not a demo slice, with every number linked to its federal rows.
- Zero wrong answers on EPA's own answer key, and zero false flags in the planted trials.
- A path from a national total to one route, to both records, to a drafted inquiry, in three clicks.

### What we learned

Much of the gap concentrates in a few pairs. One Texas pair alone accounts for 2.69 million of the
4.32 million unconfirmed tons, and its receiver filed no WR records in this release. Concentration
like that is exactly why a ledger that links every total to its rows matters more than the total.

### What's next

- Run earlier cycles and show whether a pair's records converge after revisions.
- Let a reviewer mark a pair as explained, so follow-ups are not repeated.
- Match free-text waste descriptions across the two ledgers to compare at the waste-stream level.

### Limits

A disagreement between records is not evidence of wrongdoing. The report sums a reporting year at
the facility-pair level and cannot establish custody of any shipment. Facility participation,
exclusions, revisions and ID differences all affect the result. A flag is a lead to check against
the filings. The map shows up to 50 of the largest geocoded pairs per status; the records ledger
has the full set.

### AI assistance

The starter engine, sample data and benchmark came from the hackathon starter kit. AI coding
assistants helped with application development, the interface, validation, documentation and the
demo video. All public analysis is deterministic code over the published EPA files.

---

## Built with

python, pandas, numpy, scipy, duckdb, parquet, fastapi, uvicorn, svelte, sveltekit, maplibre,
javascript, docker, render, epa-rcrainfo

## Try it out links

- https://both-ends.onrender.com
- https://github.com/rahulgunwanistudy-2005/bothEnds

## Image gallery

Upload these from `docs/media/gallery`, in order, with their captions. Use `thumbnail.jpg` as the
project thumbnail.

| File | Caption |
|---|---|
| 01-title.jpg | Both Ends lines up the two federal records behind every U.S. hazardous waste shipment. |
| 02-overview.jpg | 2025, national: 9.9 million tons shipped, 4.1 million confirmed within 10%, 4.3 million with no matching receipt on record. |
| 03-twice.jpg | The same waste is reported twice: the shipper's GM form and the receiver's WR form. |
| 04-route.jpg | The route map. A route with no matching receipt is drawn only halfway; select one to see both ends. |
| 05-pair.jpg | Both records for one route. The receiver's end is marked as a likely clerical slip: gallons and pounds swapped. |
| 06-inquiry.jpg | One click drafts an editable inquiry with both IDs, the cycle, both totals and every federal row. |
| 07-method.jpg | 62.52% of two-sided pairs agree within 10%. EPA answer key: 51 correct, 7 abstained, 0 wrong. |
| 08-how.jpg | Join, attribute, serve: computed offline, read through DuckDB, no model at runtime. |
| 09-limits.jpg | A disagreement between records is not evidence of wrongdoing. Both Ends shows where to look. |

## Before you submit

- [ ] Watch `build-video/both-ends-demo.mp4` once, then upload it to YouTube as a public video,
      with `build-video/captions.srt` as captions
- [ ] Open https://both-ends.onrender.com in a private window to wake it and check it loads
- [ ] Fill in Devpost from this page, with the YouTube link
