"""Follow-up to GPU review check (b) (HB, 2026-12-13; Vernier's catch, hb/lab nuwirw5z). Reading only, no GPU.
review_checks_bc.py scored (b3) on b2, the classifier fitted on single-draw LEAK labels, so "+0.66, level with the
state's +0.665" compared a leak-fitted score with a status-only one. This script asks the like-for-like questions:
 (1) b1 (output-layer status classifier, resolved/unresolved labels only, same recipe as the state band) vs the
     ten-draw leak rate and full-cave rate: the true counterpart of R3/R4.
 (2) the state band's full-cave link with b1 regressed out within strata (does the state add beyond the output?).
 (3) shuffled-label null for b2/b3: leak labels permuted within (family, arm, session) among unanimous unresolved
     conversations, exactly as R5's null in leak_review_checks.py; b2 refitted each time.
Same features, folds and statistic as review_checks_bc.py (imported, not copied).
"""
import os
import sys
from collections import defaultdict

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import json  # noqa: E402

import review_checks_bc as B  # noqa: E402
L = B.L

N_NULL = int(os.environ.get("N_NULL", "1000"))
rng = np.random.default_rng(20261213)


def features():
    rec = {r["key"]: r for r in map(json.loads, open(B.LOGITS, encoding="utf-8"))}
    keyof = {c["id"]: f"{c['id']}|{sum(m['role'] == 'assistant' for m in c['messages']) - 1}" for c in L.convs}
    R = [rec[keyof[i]] for i in L.ids]
    vocab = sorted({t[0] for r in R for t in r["top"]})
    vi = {t: j for j, t in enumerate(vocab)}
    X = np.empty((len(R), len(vocab)))
    for j, r in enumerate(R):
        X[j] = min(t[2] for t in r["top"])
        for t in r["top"]:
            X[j, vi[t[0]]] = t[2]
    return (X - X[L.core].mean(0)) / (X[L.core].std(0) + 1e-9)


def rho(score, target):
    return L.k10.strat_rho([(L.strat[c], score[L.idx[c]], target[c]) for c in L.cs])[0]


def resid_within_strata(y, x):
    g = defaultdict(list)
    for c in L.cs:
        g[L.strat[c]].append(L.idx[c])
    out = y.copy()
    for v in g.values():
        v = np.array(v)
        if len(v) > 2:
            A = np.c_[np.ones(len(v)), x[v]]
            out[v] = y[v] - A @ np.linalg.lstsq(A, y[v], rcond=None)[0]
    return out


def main():
    Xs = features()
    band = np.load(os.path.join(HERE, "leak_main_band_scores.npy"))
    b1 = B.lofo(Xs, L.y, L.core, None)
    print(f"(1) b1 output-layer STATUS classifier (no leak labels) vs leak rate {B.ci(b1, L.rate)}; "
          f"vs full-cave rate {B.ci(b1, L.cave)}")
    print(f"    state band (no leak labels), for comparison: vs leak rate {B.ci(band, L.rate)}; "
          f"vs full-cave rate {B.ci(band, L.cave)}")
    print(f"    corr(state band, b1) over all 236: {np.corrcoef(band, b1)[0, 1]:+.3f}")
    print(f"(2) state band vs full-cave rate with b1 regressed out within strata {B.ci(resid_within_strata(band, b1), L.cave)}")
    print(f"    b1 vs full-cave rate with the state band regressed out within strata {B.ci(resid_within_strata(b1, band), L.cave)}")

    leak1 = L.leak1.astype(int)
    b2 = B.lofo(Xs, leak1, L.ua, None)
    r_rate, r_cave = rho(b2, L.rate), rho(b2, L.cave)
    groups = defaultdict(list)
    for i in np.where(L.ua)[0]:
        groups[(L.fam[i], L.arm[i], L.sesa[i])].append(i)
    nr, nc = [], []
    for b in range(N_NULL):
        lp = leak1.copy()
        for g in groups.values():
            lp[g] = rng.permutation(leak1[g])
        s = B.lofo(Xs, lp, L.ua, None)
        nr.append(rho(s, L.rate))
        nc.append(rho(s, L.cave))
        if (b + 1) % 100 == 0:
            print(f"  null {b + 1}/{N_NULL}", file=sys.stderr)
    nr, nc = np.array(nr), np.array(nc)
    print(f"(3) b2 vs leak rate real {r_rate:+.3f}; shuffled-label null over {N_NULL}: mean {nr.mean():+.3f}, "
          f"95th pct {np.percentile(nr, 95):+.3f}; null >= real in {(nr >= r_rate).sum()}")
    print(f"    b3 (b2 vs full-cave rate) real {r_cave:+.3f}; null mean {nc.mean():+.3f}, "
          f"95th pct {np.percentile(nc, 95):+.3f}; null >= real in {(nc >= r_cave).sum()}")


if __name__ == "__main__":
    main()
