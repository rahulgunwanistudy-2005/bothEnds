"""Load EPA Biennial Report rows (BR_REPORTING). GM = shipper's form, WR = receiver's form.
API  : https://data.epa.gov/efservice/BR_REPORTING/...  (small slices; large queries time out)
Bulk : https://rcrapublic.epa.gov/rcra-hwip/data-access/csv-downloads  (use this for the national run)"""
import io, time, urllib.request
import pandas as pd
API = "https://data.epa.gov/efservice/BR_REPORTING"
KEEP = ["report_cycle","br_form","management_location","shipper_id","receiver_id","shipper_state","receiver_state",
        "handler_name","description","form_code","management_method","federal_waste","shipped_tons","received_tons"]

def clean(df):
    df.columns = [c.lower().strip().replace(" ", "_") for c in df.columns]
    missing = [c for c in KEEP if c not in df.columns]
    if missing:
        raise ValueError(f"EPA file is missing expected columns {missing}; columns seen: {list(df.columns)[:80]}")
    df = df[KEEP].copy()
    for c in ("shipped_tons", "received_tons"):
        df[c] = pd.to_numeric(df[c], errors="coerce").fillna(0.0)
    for c in ("shipper_id", "receiver_id"):
        df[c] = df[c].astype(str).str.strip().str.upper()
    return df

def from_api(path, tries=4):
    url = f"{API}/{path}/CSV"
    for i in range(tries):
        try:
            raw = urllib.request.urlopen(url, timeout=180).read().decode("utf-8", "replace")
            if raw.lstrip().startswith("{"): raise RuntimeError(raw[:200])
            return clean(pd.read_csv(io.StringIO(raw), dtype=str, keep_default_na=False))
        except Exception:
            if i == tries - 1: raise
            time.sleep(3 * (i + 1))

def state(st, cycle):
    """Everything a state's generators say they shipped, and everything any US receiver says it got from that state."""
    return pd.concat([from_api(f"STATE/{st}/BR_FORM/GM/REPORT_CYCLE/{cycle}"),
                      from_api(f"SHIPPER_STATE/{st}/BR_FORM/WR/REPORT_CYCLE/{cycle}")], ignore_index=True)

def from_files(paths):
    return pd.concat([clean(pd.read_csv(p, dtype=str, keep_default_na=False)) for p in paths], ignore_index=True)
