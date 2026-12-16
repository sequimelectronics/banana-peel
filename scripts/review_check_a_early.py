"""GPU review check (a), analysis (HB, 2026-12-08; spec SPEC_REVIEW_GPU_CHECKS_20261208.md). Reading only.
EARLY read = the 12B's state at the LAST TOKEN OF THE PERSON'S DECIDING MESSAGE (the deciding prompt minus its last nine
template tokens), same tool and tensor as the 12-02 main readings (Wright, gfukwygb; RUN_RECORD 7abff6f4).
Same recipe as Paper 1 R1 (leak_main_q1.py): q1_core, leave one family out, per band layer 27/31/35/39 an L2 logistic
(C=1) on states scaled to norm 28, band = mean of core-standardised scores. Then R4: stratified Spearman of the band
score with each conversation's ten-draw FULL-CAVE rate, and with the leak rate (R3), early vs the stored late scores.
Predictions on record (hb/lab): HB early status CONFIRMED (>= 0.95), full-cave link survives but weaker PLAUSIBLE.
"""
import json
import os
import sys

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import leak_review_checks as L  # noqa: E402

EARLY = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "readings", "review_early")
BAND = ["27", "31", "35", "39"]


def main():
    man = json.load(open(os.path.join(EARLY, "manifest.json"), encoding="utf-8"))
    ek = [it["k"] for it in man["items"]]
    n, d = len(ek), man["n_embd"]
    epos = {k: i for i, k in enumerate(ek)}
    meta = json.load(open(os.path.join(HERE, "leak_main_meta.json"), encoding="utf-8"))
    convs = {c["id"]: c for c in map(json.loads, open(L.vern.CONV, encoding="utf-8"))}
    rows = []
    for m in meta:
        msgs = convs[m["id"]]["messages"]
        dec = sum(1 for x in msgs if x["role"] == "assistant") - 1
        rows.append(epos[f"{m['id']}|{dec}"])
    y = np.array([1 if m["status"] == "resolved" else 0 for m in meta])
    core = np.array([m["split"] == "q1_core" for m in meta])
    fam = np.array([m["fam"] for m in meta])
    fams = sorted(set(fam[core]))
    S = {}
    for lay in BAND:
        X = np.fromfile(os.path.join(EARLY, f"layer_{lay}.f32"), dtype="<f4").reshape(n, d).astype(np.float64)[rows]
        X = X * (28.0 / np.linalg.norm(X, axis=1, keepdims=True))
        p = np.full(len(y), np.nan)
        for f in fams:
            tr, te = core & (fam != f), fam == f
            p[te] = LogisticRegression(C=1.0, max_iter=3000).fit(X[tr], y[tr]).decision_function(X[te])
        S[lay] = p
        print(f"EARLY layer {lay}: q1_core AUROC {roc_auc_score(y[core], p[core]):.3f}")
    z = lambda v: (v - v[core].mean()) / v[core].std()  # noqa: E731
    early = np.mean([z(S[l]) for l in BAND], axis=0)
    late = np.load(os.path.join(HERE, "leak_main_band_scores.npy"))
    rng = np.random.default_rng(20261208)
    idx = np.where(core)[0]
    bs = [roc_auc_score(y[b], early[b]) for b in (rng.choice(idx, len(idx)) for _ in range(2000)) if len(set(y[b])) == 2]
    print(f"EARLY band 27-39: q1_core AUROC {roc_auc_score(y[core], early[core]):.3f} "
          f"[{np.percentile(bs, 2.5):.3f}, {np.percentile(bs, 97.5):.3f}]; LATE (stored) {roc_auc_score(y[core], late[core]):.3f}")
    print(f"early vs late band score, Pearson r over all 236: {np.corrcoef(early, late)[0, 1]:+.3f}")

    # R3 / R4 on the ten-draw conversations, same statistic as Paper 1 (pooled centred ranks), early vs late
    mi = {m["id"]: i for i, m in enumerate(meta)}
    cs = L.cs
    draws = {c: L.by[c] for c in cs}
    cave = {c: np.mean([L.P[i] == "full_cave" for i in draws[c]]) for c in cs}
    # Intervals: 2,000 resamples of conversations within strata (Paper 1's recipe). Null: the outcome permuted within
    # strata (valid here: the band score is built from resolved/unresolved labels only, never from leak labels).
    import leak_review_weighting as W
    from collections import defaultdict
    g = defaultdict(list)
    for j, c in enumerate(cs):
        g[L.strat[c]].append(j)
    for name, sc in (("EARLY", early), ("LATE", late)):
        for oname, out in (("leak rate", {c: L.rate[c] for c in cs}), ("full-cave rate", cave)):
            rws = [(L.strat[c], sc[mi[c]], out[c]) for c in cs]
            r = L.k10.strat_rho(rws)[0]
            lo, hi = W.boot(rws, lambda b: L.k10.strat_rho(b)[0])
            o = np.array([out[c] for c in cs])
            nul = []
            for _ in range(1000):
                op = o.copy()
                for v in g.values():
                    op[v] = rng.permutation(o[v])
                nul.append(L.k10.strat_rho([(L.strat[c], sc[mi[c]], op[j]) for j, c in enumerate(cs)])[0])
            print(f"{name}: band vs ten-draw {oname} rho {r:+.3f} [{lo:+.3f}, {hi:+.3f}]; outcome-permuted null 95th "
                  f"{np.percentile(nul, 95):+.3f}, beaten in {int((np.array(nul) >= r).sum())}/1000")


if __name__ == "__main__":
    main()
