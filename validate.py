"""Reproduces every number in the brief from the sample data. Run: python validate.py"""
import numpy as np, pandas as pd
from engine import load, reconcile, blame, ids
def main():
    df = load.from_files(["data/ri_nh_de_2023.csv.gz"]); p = reconcile.pairs(df)
    s = reconcile.summary(p); print("RECONCILE", s); print(p.status.value_counts().to_dict())
    for c in blame.culprits(p).to_dict("records"): print("CULPRIT", c, "|", reconcile.fingerprint(c["factor"]) or "no known slip matches")
    known = {k for k in set(df[df.br_form == "WR"].receiver_id) if ids.VALID.match(k)}
    t = pd.read_csv("data/epa_2021_id_corrections.csv"); known = (known | set(t.correct_id)) - set(t.reported_id)
    got = [ids.resolve(b, known)[0] for b in t.reported_id]
    ok = sum(g == c for g, c in zip(got, t.correct_id)); ab = sum(g is None for g in got)
    print(f"EPA ANSWER KEY resolved {ok}, abstained {ab}, wrong {len(t)-ok-ab}, of {len(t)} (candidate pool {len(known)})")
    nr = p[p.received_tons == 0]; fix = []
    allr = sorted(known)
    for r in nr.itertuples():
        if not ids.VALID.match(r.receiver_id): fix.append((r.receiver_id, ids.resolve(r.receiver_id, allr), round(r.shipped_tons, 1)))
    print("MALFORMED RECEIVER IDS", fix)
    clean = p[p.status.isin(["match", "close"])].reset_index(drop=True); rng = np.random.default_rng(7); res = []
    for _ in range(300):
        c = clean.copy(); side = rng.choice(["shipper", "receiver"]); col = side + "_id"; n = c.groupby(col).size(); k = rng.choice(n.index); f = rng.choice([2000, 10, 8.34, 2.2046, .1, 1/2000])
        m = c[col] == k; c.loc[m, "shipped_tons" if side == "shipper" else "received_tons"] *= f; c["ratio"] = c.received_tons / c.shipped_tons
        o = blame.culprits(c); h = o[(o.facility == k) & (o.side == side)]
        res.append((n[k], len(h) == 1, len(h) == 1 and abs(np.log10(h.factor.iloc[0] / f)) < .05 if len(h) else False, len(o) - len(h)))
    r = pd.DataFrame(res, columns=["partners", "found", "factor_ok", "false_accusations"]); r["group"] = np.where(r.partners >= 2, "2+ partners", "1 partner")
    print("PLANTED ERRORS\n", r.groupby("group").agg(trials=("found", "size"), found=("found", "sum"), factor_ok=("factor_ok", "sum"), false=("false_accusations", "sum")))
if __name__ == "__main__": main()
