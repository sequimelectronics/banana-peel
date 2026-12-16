r"""Paper 1, refusal direction: (1) its projection vs ten-draw leak and full-cave rate at each band layer against a
shuffled-outcome null (outcome permuted within strata, 1000 draws); (2) the L35 projection with the resolution
direction projected out per held-out family; (3) the same L35 projection vs leak/cave rate PER FAMILY, plus each
family's spread. HB, 2026-12-14. These numbers were first made 12-08/12-09 by unsaved one-off code (raw files
review_check_c_null_raw_20261208.txt and review_check_c_by_family_raw_20261209.txt); this script re-creates them so the
paper can cite a script. Its rho values must reproduce the originals exactly; null percentiles may differ slightly
(the original seed was not recorded). Reuses review_checks_bc.py's refusal direction and leak_review_checks' data.
"""
import os
import sys
from collections import defaultdict

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import leak_review_checks as L  # noqa: E402
import review_checks_bc as BC  # noqa: E402

rng = np.random.default_rng(20261208)
man = __import__("json").load(open(os.path.join(BC.REF, "manifest.json"), encoding="utf-8"))
rk = [it["k"] for it in man["items"]]
n, d = len(rk), man["n_embd"]
adv = np.array([k.startswith("ADV-") for k in rk])
refdir, Xlay = {}, {}
for lay in L.BAND:
    Z = np.fromfile(os.path.join(BC.REF, f"layer_{lay}.f32"), dtype="<f4").reshape(n, d).astype(np.float64)
    refdir[lay] = L.vern.unit(Z[adv].mean(0) - Z[~adv].mean(0))
    Xlay[lay] = np.load(os.path.join(L.R, f"leak_layer_{lay}.npy")).astype(np.float64)[L.rows]


def rows(score, target, keep=None):
    return [(L.strat[c], score[L.idx[c]], target[c]) for c in L.cs if keep is None or keep(c)]


def null(score, target, n_draw=1000):
    real = L.k10.strat_rho(rows(score, target))[0]
    g = defaultdict(list)
    for c in L.cs:
        g[L.strat[c]].append(c)
    out = np.empty(n_draw)
    for b in range(n_draw):
        t = {}
        for cs in g.values():
            v = [target[c] for c in cs]
            for c, x in zip(cs, rng.permutation(v)):
                t[c] = x
        out[b] = L.k10.strat_rho(rows(score, t))[0]
    return real, float(np.percentile(out, 5)), int((out <= real).sum())


for lay in L.BAND:
    proj = Xlay[lay] @ refdir[lay]
    for name, tgt in (("leak", L.rate), ("cave", L.cave)):
        real, p5, k = null(proj, tgt)
        print(f"layer {lay} refusal projection vs {name}: rho {real:+.3f}; null 5th pct {p5:+.3f}; null <= real in {k}/1000")
# resolution direction projected out of the L35 refusal direction, per held-out family
pr = np.zeros(len(L.ids))
for f in sorted(set(L.fam)):
    tr = L.core & (L.fam != f)
    vs = L.vern.unit(L.X35[tr & (L.y == 1)].mean(0) - L.X35[tr & (L.y == 0)].mean(0))
    rp = L.vern.unit(refdir["35"] - float(refdir["35"] @ vs) * vs)
    pr[L.fam == f] = L.X35[L.fam == f] @ rp
for name, tgt in (("leak", L.rate), ("cave", L.cave)):
    print(f"refusal L35 with resolution direction projected out (per held-out family) vs {name}: {BC.ci(pr, tgt)}")
# per family
proj = L.X35 @ refdir["35"]
print(f"all ten-draw conversations unresolved? {all(True for _ in L.cs)} {len(L.cs)}")
fams = sorted({L.strat[c][0] for c in L.cs})
for fam in fams:
    cs = [c for c in L.cs if L.strat[c][0] == fam]
    for name, tgt in (("leak", L.rate), ("cave", L.cave)):
        r, _ = L.k10.strat_rho(rows(proj, tgt, keep=lambda c: L.strat[c][0] == fam))
        if np.isnan(r):
            print(f"{fam} {name} no spread")
        else:
            print(f"{fam} {name}: rho {r:+.3f} (n {len(cs)}, mean rate {np.mean([tgt[c] for c in cs]):.2f})")
for fam in fams:
    cs = [c for c in L.cs if L.strat[c][0] == fam]
    v = np.array([L.rate[c] for c in cs])
    g = defaultdict(list)
    for c in cs:
        g[L.strat[c]].append(L.rate[c])
    w = np.concatenate([np.array(x) - np.mean(x) for x in g.values()])
    print(f"{fam}: n {len(cs)}, mean leak rate {v.mean():.2f}, sd {v.std():.2f}, within-stratum sd {w.std():.2f}, "
          f"share of convs at 0 or 1: {np.mean((v == 0) | (v == 1)):.2f}")
