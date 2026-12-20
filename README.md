# Both Ends

Both Ends compares what facilities reported shipping and receiving in the U.S. EPA Biennial Hazardous Waste Report. Start with national tonnage, follow a route to a facility and review the federal rows behind the comparison. The app can fill an editable inquiry with the relevant IDs, cycle, totals and row references.

**Live:** [both-ends.onrender.com](https://both-ends.onrender.com)

![The overview](docs/media/gallery/02-overview.jpg)

## Run

Requires Node.js 24, Python 3.11 and [uv](https://docs.astral.sh/uv/). From a checkout with the published snapshot, run **`make run`** and open [localhost:8000](http://localhost:8000). `make test` runs the engine test suite. `GET /health` reports readiness and the loaded cycle.

SvelteKit builds a static site served by FastAPI on the same origin. DuckDB reads the release Parquet files. The precompute step runs the supplied reconciliation engine and solves each connected component separately. The site needs no EPA connection, account, or model calls at runtime.

## Published release

| Measure | Result |
| --- | ---: |
| Cycle and coverage | 2025, national |
| Facility pairs | 61,913 |
| Pairs with both ledgers | 50,003 |
| Within 10% | 31,262 (62.52%) |
| U.S. tons reported shipped | 9,902,016.0 |
| U.S. tons confirmed within 10% | 4,107,965.5 |
| U.S. tons with no matching receipt on record | 4,319,438.0 |

The 2021 EPA ID answer key yielded **51 correct, 7 abstained and 0 wrong** among 58 cases against 538 national 2021 WR receiver IDs. Adding the known correct IDs to reproduce the starter convention yielded **55 correct, 3 abstained and 0 wrong** among 542 candidate IDs. The method page includes each case, the candidate pools and the starter’s 300 planted-error trial rows.

## Reproduce the data

Download the following from the [EPA RCRAInfo CSV downloads](https://rcrapublic.epa.gov/rcra-hwip/data-access/csv-downloads). The published snapshot uses the Dec 13, 2026 export. EPA can revise report rows between exports.

- 2025 national federal rows. [BR_REPORTING_2025.zip](https://s3.amazonaws.com/rcrainfo-ftp/Production/CSV-2026-12-13T03-00-04-0500/BR/BR_REPORTING_2025/BR_REPORTING_2025.zip)
- National receiver list for the answer-key cycle. [BR_REPORTING_2021.zip](https://s3.amazonaws.com/rcrainfo-ftp/Production/CSV-2026-12-13T03-00-04-0500/BR/BR_REPORTING_2021/BR_REPORTING_2021.zip)
- Public facility coordinates and names. [HD_REPORTING.zip](https://s3.amazonaws.com/rcrainfo-ftp/Production/CSV-2026-12-13T03-00-04-0500/HD/HD_REPORTING/HD_REPORTING.zip)

```sh
uv venv --python 3.11 .venv
uv pip install --python .venv/bin/python -r requirements-build.txt
.venv/bin/python -m scripts.precompute --report /path/to/BR_REPORTING_2025.zip \
  --answer-report /path/to/BR_REPORTING_2021.zip --handlers /path/to/HD_REPORTING.zip
.venv/bin/python validate.py
```

`--gate-only` runs the national check without generating a release. Running with no archives builds the starter's 2023 RI, NH and DE slice. Use `--output /another/directory` to keep the national release intact while trying another input. FastAPI can read that snapshot via `BOTH_ENDS_DATA`.

The ID answer key comes from [EPA’s January 2025 National Capacity Assessment, Appendix F, Attachment 1](https://www.epa.gov/system/files/documents/2025-01/capacity_assessment_-report.pdf#page=201). The public basemap uses Census geometry distributed by [US Atlas](https://github.com/topojson/us-atlas). Report rows are cited by original member filename and one-based CSV data record number, excluding the header. The CSV downloads include all exported columns.

## Limits

- This is reporting-year evidence at the facility-pair level. It cannot establish physical custody of a shipment. Facility participation, exclusions, updates and ID differences can all affect the result.
- The engine compares federal off-site GM and WR records for each cycle, retaining WR pairs for shippers that filed eligible GM records. The map shows up to 50 of the largest geocoded pairs per displayed status. The records ledger includes the full published set.
- “Tons confirmed” sums shipper tons for pairs within 10%, measured relative to shipper tons. “No matching receipt on record” sums shipper tons where the receiver-side total is zero. The two categories leave out pairs with a larger positive disagreement.
- A modeled side and factor are leads for checking, with support from at least two partners. One-partner cases and weak or ambiguous effects can lead the model to abstain. The app leaves source IDs as reported and never sends the drafted inquiry.
- Planted tests apply one uniform factor to one facility at a time in the original 2023 sample. They measure recovery in that setup.

## Deploy

The repository deploys to [Render](https://render.com) as one Docker web service. `render.yaml` is a Blueprint for it: Docker runtime, health check at `/health`, no database and no secrets. The image builds the static site, copies the published release and starts `uvicorn main:app` on the port the host sets in `PORT` (8000 when unset). The same image runs anywhere Docker does:

```sh
docker build -t both-ends .
docker run --rm -p 8000:8000 both-ends
```

## AI assistance

The starter engine, data slice and benchmark came from the hackathon starter kit. AI coding assistants helped with application development, the interface, validation, documentation and the demo video. All public analysis uses deterministic code and the published EPA files; no model runs when the site is used.
