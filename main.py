"""Serve the precomputed Both Ends release and its static UI."""
import csv
import io
import json
import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

import duckdb
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from starlette.middleware.gzip import GZipMiddleware
from starlette.staticfiles import StaticFiles

ROOT = Path(__file__).resolve().parent
DATA = Path(os.environ.get("BOTH_ENDS_DATA", ROOT / "data/published"))
WEB = Path(os.environ.get("BOTH_ENDS_WEB", ROOT / "frontend/build"))
TABLES = ("pairs", "evidence", "facilities", "findings", "facility_roles")
GROUPS = {
    "all": "true",
    "shipped": "p.shipped_tons > 0",
    "confirmed": "p.receipt_match",
    "unconfirmed": "p.no_matching_receipt",
    "conflict": "p.status = 'conflict'",
    "two-sided": "p.ratio IS NOT NULL",
    "within-one": "p.status = 'match'",
}
Group = Literal["all", "shipped", "confirmed", "unconfirmed", "conflict", "two-sided", "within-one"]
Role = Literal["shipper", "receiver"]
PAGE_SIZE = 30


@asynccontextmanager
async def lifespan(app):
    with duckdb.connect(config={"threads": 2, "enable_external_access": True}) as db:
        for table in TABLES:
            path = str(DATA / f"{table}.parquet").replace("'", "''")
            db.execute(f"CREATE VIEW {table} AS SELECT * FROM read_parquet('{path}')")
        app.state.db = db
        app.state.summary = json.loads((DATA / "summary.json").read_text())
        app.state.method = json.loads((DATA / "method.json").read_text())
        yield


app = FastAPI(title="Both Ends", lifespan=lifespan)
app.add_middleware(GZipMiddleware, minimum_size=1000)
app.mount("/_app", StaticFiles(directory=WEB / "_app", check_dir=False), name="assets")


def query(request, sql, args=()):
    with request.app.state.db.cursor() as cur:
        cur.execute(sql, args)
        columns = [item[0] for item in cur.description]
        return [dict(zip(columns, row)) for row in cur.fetchall()]


def download(request, sql, args, filename):
    def chunks():
        with request.app.state.db.cursor() as cur:
            cur.execute(sql, args)
            buf = io.StringIO(newline="")
            writer = csv.writer(buf)
            writer.writerow([item[0] for item in cur.description])
            yield buf.getvalue()
            while batch := cur.fetchmany(1000):
                buf.seek(0)
                buf.truncate()
                writer.writerows(batch)
                yield buf.getvalue()

    return StreamingResponse(chunks(), media_type="text/csv", headers={
        "Content-Disposition": f'attachment; filename="{filename}"',
        "X-Content-Type-Options": "nosniff",
    })


@app.get("/health")
def health(request: Request):
    return {"status": "ok", "cycle": request.app.state.summary["cycle"]}


@app.get("/api/summary")
def summary(request: Request):
    return request.app.state.summary


@app.get("/api/method")
def method(request: Request):
    return request.app.state.method


@app.get("/api/planted.csv")
def planted_trials():
    return FileResponse(DATA / "planted.csv", media_type="text/csv", filename="both-ends-planted-trials.csv")


@app.get("/api/routes")
def routes():
    return FileResponse(DATA / "routes.json", media_type="application/geo+json", headers={
        "Cache-Control": "public, max-age=300"
    })


@app.get("/api/facilities")
def search(request: Request, q: str = Query(default="", max_length=120)):
    term = q.strip()
    if not term:
        return []
    return query(request, """
        SELECT facility_id, handler_name, location_city, state
        FROM facilities
        WHERE contains(lower(handler_name), lower(?)) OR contains(lower(facility_id), lower(?))
        ORDER BY (upper(facility_id) = upper(?)) DESC, handler_name, facility_id
        LIMIT 20
    """, (term, term, term))


def where(group, state):
    if state:
        return f"{GROUPS[group]} AND p.shipper_state = ?", (state.upper(),)
    return GROUPS[group], ()


@app.get("/api/ledger")
def ledger(request: Request, group: Group = "all", state: str = Query(default="", max_length=2),
           page: int = Query(default=1, ge=1, le=100000)):
    condition, params = where(group, state)
    count = query(request, f"SELECT count(*) AS total FROM pairs p WHERE {condition}", params)[0]["total"]
    rows = query(request, f"""
        SELECT * FROM pairs p WHERE {condition}
        ORDER BY greatest(shipped_tons, received_tons) DESC, pair_id LIMIT ? OFFSET ?
    """, (*params, PAGE_SIZE, PAGE_SIZE * (page - 1)))
    return {"total": count, "page_size": PAGE_SIZE, "rows": rows}


@app.get("/api/ledger.csv")
def ledger_csv(request: Request, group: Group = "all", state: str = Query(default="", max_length=2)):
    condition, params = where(group, state)
    return download(request, f"""
        SELECT e.* FROM evidence e JOIN pairs p USING (pair_id)
        WHERE {condition} ORDER BY p.pair_id, e.br_form, e.source_file, e.source_record
    """, params, f"both-ends-{group}-rows.csv")


@app.get("/api/facility/{facility_id}")
def facility(request: Request, facility_id: str, role: Role = "shipper",
             page: int = Query(default=1, ge=1, le=100000)):
    site = query(request, "SELECT * FROM facilities WHERE facility_id = ?", (facility_id.upper(),))
    if not site:
        raise HTTPException(404, "Facility not found in this release.")
    roles = query(request, """
        SELECT side, partners, pairs FROM facility_roles WHERE facility_id = ? ORDER BY side DESC
    """, (facility_id.upper(),))
    if not any(item["side"] == role for item in roles):
        role = roles[0]["side"]
    fits = query(request, """
        SELECT side, factor, partners, fingerprint, evidence FROM findings WHERE facility_id = ?
    """, (facility_id.upper(),))
    for fit in fits:
        fit["evidence"] = json.loads(fit["evidence"])
    rows = query(request, f"""
        SELECT * FROM pairs WHERE {role}_id = ?
        ORDER BY no_matching_receipt DESC, (status = 'conflict') DESC,
                 greatest(shipped_tons, received_tons) DESC, pair_id LIMIT ? OFFSET ?
    """, (facility_id.upper(), PAGE_SIZE, PAGE_SIZE * (page - 1)))
    site[0]["roles"] = roles
    site[0]["selected_role"] = role
    site[0]["findings"] = fits
    site[0]["rows"] = rows
    site[0]["page_size"] = PAGE_SIZE
    return site[0]


@app.get("/api/pair/{pair_id}")
def pair(request: Request, pair_id: int):
    rows = query(request, "SELECT * FROM pairs WHERE pair_id = ?", (pair_id,))
    if not rows:
        raise HTTPException(404, "Record pair not found in this release.")
    item = rows[0]
    findings = query(request, """
        SELECT side, factor, partners, fingerprint, evidence FROM findings
        WHERE (side = 'shipper' AND facility_id = ?) OR (side = 'receiver' AND facility_id = ?)
        ORDER BY side DESC
    """, (item["shipper_id"], item["receiver_id"]))
    for fit in findings:
        fit["evidence"] = json.loads(fit["evidence"])
    evidence = query(request, """
        SELECT * EXCLUDE (pair_id) FROM evidence WHERE pair_id = ?
        ORDER BY br_form, source_file, source_record
    """, (pair_id,))
    return {"pair": item, "findings": findings, "evidence": evidence}


@app.get("/api/pair/{pair_id}/rows.csv")
def pair_csv(request: Request, pair_id: int):
    if not query(request, "SELECT pair_id FROM pairs WHERE pair_id = ?", (pair_id,)):
        raise HTTPException(404, "Record pair not found in this release.")
    return download(request, """
        SELECT * EXCLUDE (pair_id) FROM evidence WHERE pair_id = ?
        ORDER BY br_form, source_file, source_record
    """, (pair_id,), f"both-ends-pair-{pair_id}.csv")


@app.get("/{path:path}", include_in_schema=False)
def web(path: str):
    if path == "_atlas.json" and (WEB / path).is_file():
        return FileResponse(WEB / path, headers={"Cache-Control": "public, max-age=86400"})
    allowed = path.rstrip("/").split("/")[0] in {"", "method", "ledger", "facility", "pair"}
    if allowed and (WEB / "index.html").is_file():
        return FileResponse(WEB / "index.html")
    return JSONResponse({"detail": "Page not found"}, status_code=404)
