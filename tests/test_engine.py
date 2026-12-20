import pandas as pd
from engine import load, reconcile, blame, ids
def P(rows): 
    d = pd.DataFrame(rows, columns=["shipper_id","receiver_id","shipped_tons","received_tons"]); d["ratio"] = d.received_tons/d.shipped_tons; return d
def test_blames_the_common_party():
    c = blame.culprits(P([("A","X",20000,10),("A","Y",40000,20),("B","X",5,5),("B","Y",7,7)]))
    assert list(c.facility) == ["A"] and c.factor[0] == 2000 and "pounds" in reconcile.fingerprint(c.factor[0])
def test_abstains_with_one_partner(): assert blame.culprits(P([("A","X",2000,1)])).empty
def test_ids_resolve_and_abstain():
    k = ["ARD069748192","ARD981057870"]
    assert ids.resolve("ARD060748192", k)[0] == "ARD069748192" and ids.resolve("ARAGONITE", k)[0] is None
def test_sample_totals():
    s = reconcile.summary(reconcile.pairs(load.from_files(["data/ri_nh_de_2023.csv.gz"])))
    assert s["pairs"] == 754 and s["seen_by_both"] == 614 and s["within_10pct"] == 402
