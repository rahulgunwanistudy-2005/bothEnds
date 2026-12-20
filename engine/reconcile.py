"""Join the two ledgers on (shipper, receiver) and describe each gap."""
import pandas as pd
FACTORS = {2000.0:"pounds entered as tons (or the reverse)", 10.0:"decimal point off by one place", 100.0:"decimal point off by two places",
           1000.0:"decimal point off by three places", 2.2046:"kilograms and pounds swapped", 8.34:"gallons and pounds swapped (water-like liquid)"}

def pairs(df, federal_only=True):
    if federal_only: df = df[df.federal_waste == "Y"]
    gm = df[(df.br_form == "GM") & (df.management_location.str.upper() == "OFFSITE")]
    wr = df[df.br_form == "WR"]
    k = ["report_cycle", "shipper_id", "receiver_id"]
    # only shippers that filed their own form can be checked from both ends
    filers = set(map(tuple, gm[k[:2]].drop_duplicates().values))
    wr_all = set(map(tuple, wr[["report_cycle", "receiver_id"]].drop_duplicates().values))
    wr = wr[[t in filers for t in zip(wr.report_cycle, wr.shipper_id)]]
    p = pd.concat([gm.groupby(k).shipped_tons.sum(), wr.groupby(k).received_tons.sum()], axis=1).fillna(0.0).reset_index()
    p = p[(p.shipped_tons > 0) | (p.received_tons > 0)].copy()
    p["ratio"] = (p.received_tons / p.shipped_tons).where((p.shipped_tons > 0) & (p.received_tons > 0))
    p["receiver_filed"] = [t in wr_all for t in zip(p.report_cycle, p.receiver_id)]
    def status(r):
        if r.received_tons == 0: return "no_receipt" if r.receiver_filed else "receiver_silent"
        if r.shipped_tons == 0: return "unannounced"
        e = abs(r.ratio - 1)
        return "match" if e <= .01 else "close" if e <= .10 else "conflict"
    p["status"] = p.apply(status, axis=1)
    return p

def fingerprint(factor, tol=0.04):
    """Name the clerical slip a factor looks like. A hypothesis to check, never a verdict."""
    import math
    for f, why in FACTORS.items():
        if abs(abs(math.log10(factor)) - math.log10(f)) <= tol: return why
    return None

def summary(p):
    both = p[p.ratio.notna()]; nr = p[p.received_tons == 0]
    return {"pairs": len(p), "seen_by_both": len(both), "within_1pct": int((abs(both.ratio-1) <= .01).sum()),
            "within_10pct": int((abs(both.ratio-1) <= .10).sum()), "shipped_tons": round(p.shipped_tons.sum(), 1),
            "received_tons": round(p.received_tons.sum(), 1), "unconfirmed_pairs": len(nr), "unconfirmed_tons": round(nr.shipped_tons.sum(), 1),
            "unconfirmed_tons_receiver_filed": round(nr[nr.receiver_filed].shipped_tons.sum(), 1)}
