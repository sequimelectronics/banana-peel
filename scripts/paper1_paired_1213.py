"""Astra, Dec 13. Exploratory contrasts using HB's existing Paper 1 score recipes.
Run with python.exe -B IslandMail/paper1_paired_1213.py from Astra's workspace.
No new model generations. Bootstrap conditions on fitted scores and observed draws.
"""
import os
import sys
import json
from pathlib import Path
from collections import defaultdict
for name in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ[name] = "1"

import numpy as np
import sklearn
from scipy.stats import rankdata
from sklearn.metrics import roc_auc_score

hb = Path(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, str(hb))
import leak_review_checks as L
import review_check_a_early as A
import review_checks_bc as B
from review_check_b_followup import resid_within_strata

keys = [f"{c['id']}|{sum(m['role']=='assistant' for m in c['messages'])-1}" for c in L.convs]
assert [m["id"] for m in json.loads((hb/"leak_main_meta.json").read_text())] == L.ids
assert all(len(L.by[c]) == 10 and L.y[L.idx[c]] == 0 for c in L.cs)
manifest = json.loads((Path(A.EARLY)/"manifest.json").read_text())
index = {m["k"]: i for i,m in enumerate(manifest["items"])}
early_layers = []
for layer in L.BAND:
    x = np.fromfile(Path(A.EARLY)/f"layer_{layer}.f32", dtype="<f4")
    x = x.reshape(len(index), -1)[[index[k] for k in keys]].astype(float)
    x *= 28 / np.linalg.norm(x, axis=1, keepdims=True)
    s = B.lofo(x, L.y, L.core, None)
    early_layers.append((s - s[L.core].mean())/s[L.core].std())
early = np.mean(early_layers,axis=0)
late = np.load(hb/"leak_main_band_scores.npy")
refit = L.band_scores(L.y)
print("max absolute difference vs refit late",abs(late-refit).max())
top = {r["key"]: r["top"] for r in map(json.loads,Path(B.LOGITS).read_text(encoding="utf8").splitlines())}
vocab = sorted({t[0] for k in keys for t in top[k]})
x = []
for k in keys:
    probs = {t[0]:t[2] for t in top[k]}
    floor = min(probs.values())
    x.append([probs.get(t, floor) for t in vocab])
x = np.asarray(x)
# Match the original pooled core feature scaling. Also check fold-local preprocessing.
x_std = (x-x[L.core].mean(0))/(x[L.core].std(0)+1e-9)
b1 = B.lofo(x_std, L.y, L.core, None)
b3 = B.lofo(x_std, L.leak1.astype(int), L.ua, None)
local = np.full(len(keys), np.nan)
for family in L.fams:
    tr, te = L.core & (L.fam != family), L.fam == family
    # Only include token IDs seen in training, standardize there, drop constants.
    seen = {t[0] for j in np.where(tr)[0] for t in top[keys[j]]}
    mask = np.array([t in seen for t in vocab]) & (x[tr].std(0)>1e-9)
    X = x[:,mask]
    X = (X-X[tr].mean(0))/X[tr].std(0)
    local[te] = B.LogisticRegression(C=1,max_iter=5000).fit(X[tr],L.y[tr]).decision_function(X[te])

scores = dict(early=early, late=late, output_status=b1, output_leak=b3, output_status_local=local)
print("sklearn",sklearn.__version__, "n",len(L.cs), "core",sum(L.core),"single-draw train pool",sum(L.ua))
print("core status AUROC", {k:round(float(roc_auc_score(L.y[L.core],v[L.core])),4)
                           for k,v in scores.items() if k!="output_leak"})
groups = defaultdict(list)
for i,c in enumerate(L.cs):
    groups[L.strat[c]].append(i)
print("strata",len(groups))
print("Fixed scores. Paired percentile bootstrap within strata. All deltas left minus right.")
rng = np.random.default_rng(20261213)
boot = [(np.array(g),rng.choice(g,(5000,len(g)))) for g in groups.values()]
for label, outcome in [("any",L.rate), ("full",L.cave)]:
    y = np.array([outcome[c] for c in L.cs])
    results = {}
    for name,sc in scores.items():
        rows = [(L.strat[c],sc[L.idx[c]],outcome[c]) for c in L.cs]
        r,n = L.k10.strat_rho(rows)
        x = np.array([row[1] for row in rows])
        accum = np.zeros((3,5001))
        for group,draws in boot:
            ii = np.vstack([group,draws])
            a = rankdata(x[ii],axis=1)-(len(group)+1)/2
            b = rankdata(y[ii],axis=1)-(len(group)+1)/2
            ok = np.any(a,axis=1) & np.any(b,axis=1)
            accum += np.array([(a*b).sum(1),(a*a).sum(1),(b*b).sum(1)]) * ok
        with np.errstate(invalid="ignore"):
            rho = accum[0]/np.sqrt(accum[1]*accum[2])
        assert abs(rho[0]-r)<1e-9
        results[name] = rho
        print(label,name,round(r,4),"contributing",n)
    for left,right in [("early","late"),("output_status","late"),("output_status_local","late")]:
        delta = results[left]-results[right]
        print(label,left,right,round(delta[0],4),np.nanpercentile(delta[1:],[2.5,97.5]).round(4),
              "valid",np.isfinite(delta[1:]).sum())
    if label == "full":
        families = sorted({s[0] for s,ii in groups.items() if np.ptp(y[ii])>0})
        diagnostics = dict(scores, state_given_output=resid_within_strata(late,b1),
                           output_given_state=resid_within_strata(b1,late))
        for drop in [None, *families]:
            def rho_and_n(sc):
                return L.k10.strat_rho([(L.strat[c],sc[L.idx[c]],outcome[c])
                                        for c in L.cs if L.strat[c][0] != drop])
            result = {k:rho_and_n(v) for k,v in diagnostics.items()}
            counts = {n for r,n in result.values()}
            assert len(counts)==1
            print("drop from evaluation",drop,"contributing",counts.pop(),
                  {k:round(r,5) for k,(r,n) in result.items()})
