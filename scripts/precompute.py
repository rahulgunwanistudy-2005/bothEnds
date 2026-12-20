"""Build the published read-only tables from public EPA exports."""
import argparse
import json
from pathlib import Path
from zipfile import ZipFile

import duckdb
import numpy as np
import pandas as pd
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

from engine import blame, ids, load, reconcile

KEY = ["report_cycle", "shipper_id", "receiver_id"]
SOURCE = "https://rcrapublic.epa.gov/rcra-hwip/data-access/csv-downloads"
ANSWER = "https://www.epa.gov/system/files/documents/2025-01/capacity_assessment_-report.pdf#page=201"
SAMPLE = Path("data/ri_nh_de_2023.csv.gz")
NO_RECEIPT = ["no_receipt", "receiver_silent"]


def csv_chunks(path, columns=None):
    options = dict(dtype=str, keep_default_na=False, encoding_errors="replace", chunksize=100_000)
    if columns:
        options["usecols"] = lambda col: col.lower().strip().replace(" ", "_") in columns
    if path.suffix.lower() == ".zip":
        with ZipFile(path) as archive:
            for name in sorted(archive.namelist()):
                if not name.lower().endswith(".csv"):
                    continue
                with archive.open(name) as member:
                    yield from ((name, chunk) for chunk in pd.read_csv(member, **options))
    else:
        yield from ((path.name, chunk) for chunk in pd.read_csv(path, **options))


def load_report(path, evidence=True):
    frames = []
    for filename, raw in csv_chunks(path, None if evidence else load.KEEP):
        raw.columns = [c.lower().strip().replace(" ", "_") for c in raw.columns]
        mask = raw.federal_waste.eq("Y") & (
            raw.br_form.eq("WR") | (raw.br_form.eq("GM") & raw.management_location.str.upper().eq("OFFSITE"))
        )
        records = raw.loc[mask].copy()
        records.insert(0, "source_record", records.index + 1)
        records.insert(0, "source_file", filename)
        frames.append(records)
    source = pd.concat(frames, ignore_index=True)
    return load.clean(source.copy()), source


def gate(pairs):
    stats = reconcile.summary(pairs)
    both = stats["seen_by_both"]
    stats["agreement_pct"] = round(100 * stats["within_10pct"] / both, 2) if both else 0.0
    stats["passed"] = both > 0 and 2 * stats["within_10pct"] >= both
    return stats


def components(pairs):
    two = pairs[pairs.ratio.notna()].copy()
    if two.empty:
        return
    left, sources = pd.factorize(two.shipper_id)
    right, targets = pd.factorize(two.receiver_id)
    size = len(sources) + len(targets)
    graph = coo_matrix((np.ones(len(two)), (left, right + len(sources))), shape=(size, size))
    _, labels = connected_components(graph, directed=False)
    yield from (part for _, part in two.groupby(labels[left], sort=False))


def solve(pairs):
    result = {}
    for part in components(pairs):
        if len(part) < 2:
            continue
        # The independent bipartite components have no shared LP variables.
        shipper, receiver = blame.fit(part)
        effect = part.receiver_id.map(receiver) - part.shipper_id.map(shipper)
        ratio = np.log10(part.ratio)
        for side, fit in [("shipper", shipper), ("receiver", receiver)]:
            focused = fit[fit.abs() > 0.2]
            col = f"{side}_id"
            other = "receiver_id" if side == "shipper" else "shipper_id"
            local = part.assign(ratio_log=ratio, effect=effect)
            for facility, rows in local[local[col].isin(focused.index)].groupby(col):
                signed = focused[facility] * (-1 if side == "shipper" else 1)
                # Count an independent partner when this term improves the fit for its edge.
                improved = (rows.ratio_log - rows.effect).abs() + 1e-9 < (
                    rows.ratio_log - rows.effect + signed
                ).abs()
                partners = rows.loc[improved, other].nunique()
                if partners >= 2:
                    factor = float(f"{10 ** focused[facility]:.4g}")
                    result[(side, facility)] = dict(
                        side=side, factor=factor, partners=int(partners),
                        evidence=rows.loc[improved, "pair_id"].tolist(),
                        fingerprint=reconcile.fingerprint(factor),
                    )
    return result


def receiver_ids(path):
    known = set()
    for _, chunk in csv_chunks(path, {"br_form", "receiver_id"}):
        chunk.columns = [c.lower().strip().replace(" ", "_") for c in chunk.columns]
        known.update(chunk.loc[chunk.br_form.eq("WR"), "receiver_id"].str.strip().str.upper().unique())
    return {value for value in known if ids.VALID.fullmatch(value)}


def answer_key(known, label, include_key_ids):
    key = pd.read_csv("data/epa_2021_id_corrections.csv", dtype=str)
    if include_key_ids:
        known = (known | set(key.correct_id)) - set(key.reported_id)
    rows = []
    for item in key.itertuples(index=False):
        proposed, distance = ids.resolve(item.reported_id, known)
        outcome = "correct" if proposed == item.correct_id else "abstained" if proposed is None else "wrong"
        rows.append(dict(reported=item.reported_id, expected=item.correct_id, proposed=proposed,
                         distance=distance if proposed else None, outcome=outcome))
    return dict(label=label, seeded=include_key_ids, candidates=len(known), candidate_ids=sorted(known), total=len(rows), rows=rows,
                **{name: sum(row["outcome"] == name for row in rows)
                   for name in ["correct", "abstained", "wrong"]})


def planted_errors():
    # Use the starter's fixed experiment, including the original sample and random seed.
    clean = reconcile.pairs(load.from_files([SAMPLE]))
    clean = clean[clean.status.isin(["match", "close"])].reset_index(drop=True)
    rng = np.random.default_rng(7)
    results = {group: dict(group=group, trials=0, found=0, factor_ok=0, false=0)
               for group in ["1 partner", "2+ partners"]}
    trials = []
    for trial_number in range(1, 301):
        trial = clean.copy()
        side = rng.choice(["shipper", "receiver"])
        col = f"{side}_id"
        count = trial.groupby(col).size()
        site = rng.choice(count.index)
        factor = rng.choice([2000, 10, 8.34, 2.2046, .1, 1 / 2000])
        trial.loc[trial[col].eq(site), "shipped_tons" if side == "shipper" else "received_tons"] *= factor
        trial["ratio"] = trial.received_tons / trial.shipped_tons
        found = blame.culprits(trial)
        correct = found[(found.facility == site) & (found.side == side)]
        partners = int(count[site])
        group = "1 partner" if partners == 1 else "2+ partners"
        factor_found = float(correct.factor.iloc[0]) if len(correct) else None
        factor_ok = factor_found is not None and abs(np.log10(factor_found / factor)) < .05
        other_flags = len(found) - len(correct)
        row = results[group]
        row["trials"] += 1
        row["found"] += len(correct)
        row["factor_ok"] += int(factor_ok)
        row["false"] += other_flags
        trials.append(dict(trial=trial_number, facility_id=site, side=side, partners=partners,
                           planted_factor=factor, recovered_factor=factor_found,
                           side_found=bool(len(correct)), factor_ok=factor_ok, other_flags=other_flags))
    return list(results.values()), pd.DataFrame(trials)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--report", type=Path, default=SAMPLE)
    cli.add_argument("--answer-report", type=Path)
    cli.add_argument("--handlers", type=Path)
    cli.add_argument("--output", type=Path, default=Path("data/published"))
    cli.add_argument("--gate-only", action="store_true")
    args = cli.parse_args()
    national = args.report.resolve() != SAMPLE.resolve()
    clean, raw = load_report(args.report, evidence=not args.gate_only)
    pairs = reconcile.pairs(clean)
    national_gate = gate(pairs)
    print(json.dumps(national_gate), flush=True)
    if not args.gate_only:
        publish(args, clean, raw, pairs, national_gate, national)


def facilities(clean, raw, pairs, handler_path):
    columns = ["handler_name", "location_city", "location_state"]
    records = clean[["br_form", "shipper_id", "receiver_id", "handler_name"]].copy()
    for col in columns[1:]:
        records[col] = raw[col] if col in raw else ""
    records["facility_id"] = records.shipper_id.where(records.br_form.eq("GM"), records.receiver_id)
    index = records[records.facility_id.ne("")].drop_duplicates("facility_id").set_index("facility_id")
    left = pairs[["shipper_id", "shipper_state"]].set_axis(["facility_id", "state"], axis=1)
    right = pairs[["receiver_id", "receiver_state"]].set_axis(["facility_id", "state"], axis=1)
    sites = pd.concat([left, right]).sort_values("state", ascending=False).drop_duplicates("facility_id")
    sites = sites.join(index[columns], on="facility_id").fillna("")
    sites["state"] = sites.location_state.where(sites.location_state.ne(""), sites.state)
    sites = sites.drop(columns="location_state")
    sites["handler_name"] = sites.handler_name.where(sites.handler_name.ne(""), sites.facility_id)
    sites.loc[sites.facility_id.eq(""), "handler_name"] = "Receiver ID not reported"
    sites["longitude"] = np.nan
    sites["latitude"] = np.nan
    if handler_path:
        wanted = set(sites.facility_id) - {""}
        keys = {"handler_id", "latitude", "longitude", "latitude83", "longitude83",
                "latitude_83", "longitude_83", "location_latitude", "location_longitude", "handler_name", "location_city", "location_state"}
        matched = []
        for _, chunk in csv_chunks(handler_path, keys):
            chunk.columns = [c.lower().strip().replace(" ", "_") for c in chunk.columns]
            matched.append(chunk[chunk.handler_id.isin(wanted)])
        handlers = pd.concat(matched).drop_duplicates("handler_id").set_index("handler_id")
        for axis, bound in [("longitude", 180), ("latitude", 90)]:
            field = next((name for name in (f"location_{axis}", axis, f"{axis}83", f"{axis}_83") if name in handlers), None)
            if field:
                values = pd.to_numeric(sites.facility_id.map(handlers[field]), errors="coerce")
                sites[axis] = values.where(values.abs().between(0.001, bound))
        for col in columns:
            target = "state" if col == "location_state" else col
            if col in handlers:
                lookup = sites.facility_id.map(handlers[col]).fillna("")
                replace = sites[target].eq("") | sites[target].eq(sites.facility_id)
                sites[target] = sites[target].where(~replace | lookup.eq(""), lookup)
    return sites


def add_states(pairs, clean):
    for side in ("shipper", "receiver"):
        col, state = f"{side}_id", f"{side}_state"
        reporting_form = "GM" if side == "shipper" else "WR"
        choices = clean.loc[clean[state].ne(""), KEY + [state, "br_form"]].drop_duplicates()
        choices["own_record"] = choices.br_form.eq(reporting_form)
        choices = choices.sort_values("own_record", ascending=False)
        preferred = choices.drop_duplicates(KEY).set_index(KEY)[state]
        fallback = choices.drop_duplicates(col).set_index(col)[state]
        pairs[state] = pairs.set_index(KEY).index.map(preferred)
        pairs[state] = pairs[state].fillna(pairs[col].map(fallback)).fillna("")
    return pairs


def map_data(pairs, sites):
    locations = sites.set_index("facility_id")
    mapped = pairs.copy()
    for side in ("shipper", "receiver"):
        for axis in ("longitude", "latitude"):
            mapped[f"{side}_{axis}"] = mapped[f"{side}_id"].map(locations[axis])
    geo_cols = [f"{side}_{axis}" for side in ("shipper", "receiver") for axis in ("longitude", "latitude")]
    mapped = mapped[(mapped.shipped_tons > 0) & mapped[geo_cols].notna().all(axis=1)]
    # Pick auditable individual routes by status and tonnage to keep the first view light.
    selected = []
    for group, filter_mask in [
        ("confirmed", mapped.status.isin(["match", "close"])),
        ("unconfirmed", mapped.status.isin(NO_RECEIPT)),
        ("conflict", mapped.status.eq("conflict")),
    ]:
        chosen = mapped[filter_mask].nlargest(50, "shipped_tons")
        selected.extend((group, row) for row in chosen.itertuples(index=False))

    features = []
    for group, row in selected:
        x1, y1 = row.shipper_longitude, row.shipper_latitude
        x2, y2 = row.receiver_longitude, row.receiver_latitude
        delta = (x2 - x1 + 180) % 360 - 180
        rise = min(12.0, max(0.65, abs(delta) * .23 + abs(y2 - y1) * .22))
        segments = 12 if group == "unconfirmed" else 24
        points = []
        for i in range(segments + 1):
            t = i / 24
            lon = x1 + delta * t
            lat = y1 + (y2 - y1) * t + rise * 4 * t * (1 - t)
            points.append([round(lon, 4), round(lat, 4)])
        data = dict(pair_id=row.pair_id, group=group, tons=row.shipped_tons,
                    shipper=row.shipper_name, receiver=row.receiver_name)
        for coords, kind in [(points, "LineString"), (points[0], "Point"), (points[-1], "Point")]:
            features.append(dict(type="Feature", properties=data, geometry=dict(type=kind, coordinates=coords)))
    return dict(type="FeatureCollection", features=features), len(mapped), len(selected)


def write_table(conn, output, name, frame):
    conn.register("output_frame", frame)
    path = str(output / f"{name}.parquet").replace("'", "''")
    conn.execute(f"COPY output_frame TO '{path}' (FORMAT PARQUET, COMPRESSION ZSTD)")
    conn.unregister("output_frame")


def publish(args, clean, raw, pairs, national_gate, national):
    pairs = add_states(pairs, clean)
    states = {state: gate(part) for state, part in pairs.groupby("shipper_state") if state}
    if not national_gate["passed"]:
        eligible = {state for state, summary in states.items() if summary["passed"]}
        pairs = pairs[pairs.shipper_state.isin(eligible)].copy()
        if pairs.empty:
            raise SystemExit("G1 failed nationally and no individual state passed the threshold.")
    pairs = pairs.sort_values(KEY).reset_index(drop=True)
    pairs.insert(0, "pair_id", np.arange(1, len(pairs) + 1))
    sites = facilities(clean, raw, pairs, args.handlers)
    names = sites.set_index("facility_id").handler_name
    for side in ("shipper", "receiver"):
        pairs[f"{side}_name"] = pairs[f"{side}_id"].map(names).fillna("")
    print(f"Published scope: {len(pairs):,} pairs. Solving components.", flush=True)
    findings = solve(pairs)
    findings_table = pd.DataFrame(
        [{"facility_id": key[1], **value, "evidence": json.dumps(value["evidence"])}
         for key, value in findings.items()],
        columns=["facility_id", "side", "factor", "partners", "evidence", "fingerprint"],
    ).astype({"facility_id": str, "side": str, "factor": float, "partners": int, "evidence": str})
    pairs["shipper_flag"] = pairs.shipper_id.map(lambda value: ("shipper", value) in findings)
    pairs["receiver_flag"] = pairs.receiver_id.map(lambda value: ("receiver", value) in findings)
    pairs["receipt_match"] = pairs.status.isin(["match", "close"])
    pairs["no_matching_receipt"] = pairs.status.isin(NO_RECEIPT)

    references = clean[KEY].assign(raw_index=raw.index).merge(pairs[KEY + ["pair_id"]], on=KEY)
    evidence = raw.join(references.set_index("raw_index").pair_id, how="inner").sort_values(
        ["pair_id", "br_form", "source_file", "source_record"]
    )
    roster = sites[sites.facility_id.ne("")].sort_values(["handler_name", "facility_id"])
    rollups = []
    for side in ("shipper", "receiver"):
        indexed = pairs[pairs[f"{side}_id"].ne("")].copy()
        indexed["partner"] = indexed[f'{"receiver" if side == "shipper" else "shipper"}_id'].where(
            indexed.ratio.notna() & indexed[f'{"receiver" if side == "shipper" else "shipper"}_id'].ne("")
        )
        grouped = indexed.groupby(f"{side}_id")
        count = grouped.partner.nunique()
        rollups.append(pd.DataFrame({"facility_id": count.index, "side": side, "partners": count.values,
                                    "pairs": grouped.size().values}))
    facility_roles = pd.concat(rollups, ignore_index=True)

    geo, mappable, shown = map_data(pairs, sites)
    mapped = {f["properties"]["pair_id"] for f in geo["features"]}
    demo = pairs[pairs.status.eq("conflict") & (pairs.shipper_flag | pairs.receiver_flag)].nlargest(1, "shipped_tons")
    if demo.empty:
        demo = pairs.nlargest(1, "shipped_tons")
    overview = []
    for group, mask in [("unconfirmed", pairs.no_matching_receipt), ("conflict", pairs.status.eq("conflict")),
                        ("confirmed", pairs.receipt_match)]:
        short = pairs[mask & pairs.pair_id.isin(mapped)].nlargest(6, "shipped_tons")
        if short.empty:
            short = pairs[mask].nlargest(6, "shipped_tons")
        overview.extend(dict(group=group, **row) for row in short.drop(columns="ratio").to_dict("records"))

    if args.answer_report:
        known = receiver_ids(args.answer_report)
        scores = [answer_key(known, f"National {args.answer_report.stem[-4:]} WR receiver list", seeded)
                  for seeded in [True, False]]
    else:
        known = {value for value in clean.loc[clean.br_form.eq("WR"), "receiver_id"].unique()
                 if ids.VALID.fullmatch(value)}
        label = "National release WR receiver list" if national else "Starter sample WR receiver list"
        scores = [answer_key(known, label, True)]
    print([{k: v for k, v in score.items() if k not in {"rows", "candidate_ids"}} for score in scores], flush=True)
    cycle = str(clean.report_cycle.iloc[0])
    full_scope = national and national_gate["passed"]
    scope = "National" if full_scope else ", ".join(sorted(set(pairs.shipper_state) - {""}))
    summary = dict(
        cycle=cycle, scope=scope, full_scope=full_scope, source=SOURCE, national_input=national,
        **gate(pairs),
        confirmed_tons=round(pairs.loc[pairs.receipt_match, "shipped_tons"].sum(), 1),
        mappable=mappable, mapped=shown, coverage=overview, demo_pair=int(demo.pair_id.iloc[0]),
    )
    planted, planting_trials = planted_errors()
    method = dict(
        answer_source=ANSWER, answers=scores, planted=planted, states=states,
        national_gate=national_gate, national_input=national, report=args.report.name,
        answer_report=args.answer_report.name if args.answer_report else None,
        handlers=args.handlers.name if args.handlers else None,
    )
    args.output.mkdir(parents=True, exist_ok=True)
    planting_trials.to_csv(args.output / "planted.csv", index=False)
    with duckdb.connect(config={"threads": 2}) as db:
        for name, frame in [("pairs", pairs), ("evidence", evidence), ("facilities", roster),
                            ("findings", findings_table), ("facility_roles", facility_roles)]:
            write_table(db, args.output, name, frame)
    for name, data in [("summary", summary), ("method", method), ("routes", geo)]:
        (args.output / f"{name}.json").write_text(json.dumps(data, ensure_ascii=False, allow_nan=False), encoding="utf-8")


if __name__ == "__main__":
    main()
