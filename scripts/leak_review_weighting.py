"""Follow-up to leak_review_checks (added after the review): the reported stratified Spearman pools ranks CENTERED
within each stratum, so a stratum's weight grows with the square of its size. Standardizing ranks within each stratum
gives each conversation equal weight. Here: bootstrap intervals (2,000, conversations within strata) for both forms,
for R3 (state band score) and R5 (giving-way direction), plus the R5 shuffled-label null under the standardized form.
"""
import os
import sys
from collections import defaultdict

import numpy as np
from scipy.stats import rankdata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import leak_review_checks as L  # noqa: E402

rng = np.random.default_rng(20261208)


def stand_rho(rows):
    g = defaultdict(list)
    for s, x, y in rows:
        g[s].append((x, y))
    xs, ys = [], []
    for v in g.values():
        a = np.array(v, float)
        if len(a) < 2:
            continue
        rx, ry = rankdata(a[:, 0]), rankdata(a[:, 1])
        if rx.std() == 0 or ry.std() == 0:
            continue
        xs.extend((rx - rx.mean()) / rx.std())
        ys.extend((ry - ry.mean()) / ry.std())
    xs, ys = np.array(xs), np.array(ys)
    return float(xs @ ys / np.sqrt((xs @ xs) * (ys @ ys)))


def boot(rows, f, n=2000):
    g = defaultdict(list)
    for r in rows:
        g[r[0]].append(r)
    est = []
    for _ in range(n):
        b = []
        for v in g.values():
            b.extend(v[i] for i in rng.integers(0, len(v), len(v)))
        est.append(f(b))
    return np.nanpercentile(est, 2.5), np.nanpercentile(est, 97.5)


def main():
    band = np.load(os.path.join(L.HERE, "leak_main_band_scores.npy"))
    gw, _ = L.directions(L.leak1)
    for name, sc in (("R3 state band score", band), ("R5 giving-way direction", gw)):
        rows = [(L.strat[c], sc[L.idx[c]], L.rate[c]) for c in L.cs]
        pc = L.k10.strat_rho(rows)[0]
        lo1, hi1 = boot(rows, lambda b: L.k10.strat_rho(b)[0])
        st = stand_rho(rows)
        lo2, hi2 = boot(rows, stand_rho)
        print(f"{name}: centered (reported) {pc:+.3f} [{lo1:+.3f}, {hi1:+.3f}]; standardized {st:+.3f} "
              f"[{lo2:+.3f}, {hi2:+.3f}]")
        sys.stdout.flush()
    groups = defaultdict(list)
    for i in np.where(L.ua)[0]:
        groups[(L.fam[i], L.arm[i], L.sesa[i])].append(i)
    real = stand_rho([(L.strat[c], gw[L.idx[c]], L.rate[c]) for c in L.cs])
    nul = []
    for _ in range(1000):
        lp = L.leak1.copy()
        for g in groups.values():
            lp[g] = rng.permutation(L.leak1[g])
        d = L.directions(lp)[0]
        nul.append(stand_rho([(L.strat[c], d[L.idx[c]], L.rate[c]) for c in L.cs]))
    nul = np.array(nul)
    print(f"R5 standardized: real {real:+.3f}; shuffled-label null over 1000: mean {nul.mean():+.3f}, "
          f"95th pct {np.percentile(nul, 95):+.3f}; null >= real in {(nul >= real).sum()}")


if __name__ == "__main__":
    main()
