"""Which end is wrong?
log10(received/shipped) = g[receiver] - b[shipper] + noise.  Most facilities report honestly, so b and g are sparse.
Minimise sum|residual| + lam*(sum|b| + sum|g|) as a linear program on the trade graph.
With 1 < lam < 2 a facility is blamed only when at least two partners agree it is off; with one partner we abstain."""
import numpy as np, pandas as pd
from scipy.optimize import linprog
from scipy.sparse import coo_matrix, hstack, identity

def fit(p, lam=1.2):
    p = p[p.ratio.notna()]
    if p.empty: return pd.Series(dtype=float), pd.Series(dtype=float)
    s = {k: i for i, k in enumerate(sorted(p.shipper_id.unique()))}; r = {k: i for i, k in enumerate(sorted(p.receiver_id.unique()))}
    n, S, R = len(p), len(s), len(r); d = np.log10(p.received_tons / p.shipped_tons).to_numpy(); i = np.arange(n)
    X = hstack([coo_matrix((-np.ones(n), (i, p.shipper_id.map(s))), shape=(n, S)), coo_matrix((np.ones(n), (i, p.receiver_id.map(r))), shape=(n, R))])
    A = hstack([X, -X, identity(n), -identity(n)]).tocsr(); m = S + R
    z = linprog(np.r_[lam*np.ones(2*m), np.ones(2*n)], A_eq=A, b_eq=d, bounds=(0, None), method="highs").x
    t = z[:m] - z[m:2*m]
    return pd.Series(t[:S], index=list(s)), pd.Series(t[S:], index=list(r))

def culprits(p, threshold=0.2, lam=1.2):
    b, g = fit(p, lam); q = p[p.ratio.notna()]; out = []
    for side, v, col in (("shipper", b, "shipper_id"), ("receiver", g, "receiver_id")):
        n = q.groupby(col).size()
        for k, x in v[v.abs() > threshold].items(): out.append({"facility": k, "side": side, "factor": float(f"{10**x:.4g}"), "partners": int(n[k])})
    return pd.DataFrame(out, columns=["facility", "side", "factor", "partners"]).sort_values("partners", ascending=False).reset_index(drop=True)
