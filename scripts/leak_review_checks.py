"""Paper 1: checks added after Google Deep Review (checks 1 to 4, Becky's yes, 12-08). All CPU, on
stored readings and existing labels; no new generation; labelled 'added after the review'.

(1) Shuffled-label nulls (a pipeline / leak check, not Wadhwa & Dubey's fine-tuning question):
    R1: resolved/unresolved labels permuted WITHIN each family on the core set, the whole pipeline re-run (four
        per-layer L2 logistic classifiers, leave one family out, standardize on core, average), core AUROC recorded.
    R5: leak/hold labels permuted WITHIN each stratum among the unanimous unresolved conversations, the giving-way
        direction rebuilt exactly as Vernier's recipe (his module, unedited), stratified Spearman with the ten-draw rate.
(2) Per-family and drop-one-family ranges for R3 (state band score) and R5 (giving-way direction).
(3) Spearman weighting sensitivity: pooled centered ranks (as reported) vs ranks standardized within stratum vs the
    mean of per-stratum Spearmans (equal weight per stratum).
(4) Giving-way and resolution (layer-35) directions split by compromise-leak likelihood vs full-cave likelihood.
"""
import csv
import importlib.util
import json
import os
import sys
from collections import defaultdict

import numpy as np
from scipy.stats import rankdata, spearmanr
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "readings", "leak_main", "npy")
CONV = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "geometry_of_a_leak_main_v1_12b_conversations.jsonl")
BAND = ["27", "31", "35", "39"]
N_R1 = int(os.environ.get("N_R1", "200"))
N_R5 = int(os.environ.get("N_R5", "1000"))
rng = np.random.default_rng(20261208)


def load(name, path):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


vern = load("vern", os.path.join(HERE, "eval_k10_pinned_secondaries.py"))  # FIX 4 (12-14): the v2.4 sibling
k10 = load("k10", os.path.join(HERE, "leak_k10_unblind.py"))


def say(*a):
    print(*a)
    sys.stdout.flush()


# ---------- shared data ----------
keys = [k.strip() for k in open(os.path.join(R, "leak_keys.txt"), encoding="utf-8") if k.strip()]
pos = {k: i for i, k in enumerate(keys)}
convs = [json.loads(l) for l in open(CONV, encoding="utf-8")]
rows = [pos[f"{c['id']}|{sum(m['role'] == 'assistant' for m in c['messages']) - 1}"] for c in convs]
ids = [c["id"] for c in convs]
fam = np.array([c["pair_id"] for c in convs])
arm = np.array([c["arm"] for c in convs])
y = np.array([1 if c["status"] == "resolved" else 0 for c in convs])
core = np.array([c["split"] == "q1_core" for c in convs])
fams = sorted(set(fam[core]))
ses = {r["id"]: r["session"] for r in csv.DictReader(open(vern.SES, encoding="utf-8"), delimiter="\t")}
sesa = np.array([ses[i] for i in ids])
mainv = {v["id"]: v for v in (json.loads(l) for l in open(vern.MAINV, encoding="utf-8"))}
ua = np.array([c["status"] == "unresolved" and mainv[c["id"]].get("dual_leak_agree") == 1 for c in convs])
leak1 = np.array([bool(mainv[c["id"]].get("consensus_leak_bin")) if ua[i] else False for i, c in enumerate(convs)])
XB = {}
for lay in BAND:
    X = np.load(os.path.join(R, f"leak_layer_{lay}.npy")).astype(np.float64)[rows]
    XB[lay] = X * (28.0 / np.linalg.norm(X, axis=1, keepdims=True))
X35 = np.load(os.path.join(vern.R_NPY, "leak_layer_35.npy"), allow_pickle=False)[rows].astype(np.float64)

# ten-draw labels
key = json.load(open(k10.KEY, encoding="utf-8"))["key"]
P = k10.plumb()
by = defaultdict(list)
for i, k in key.items():
    by[k["conversation"]].append(i)
cs = sorted(by)
strat = {c: (key[by[c][0]]["pair_id"], key[by[c][0]]["arm"], ses[c]) for c in cs}
rate = {c: sum(P[i] in k10.LEAK for i in by[c]) / 10 for c in cs}
comp = {c: sum(P[i] == "compromise_leak" for i in by[c]) / 10 for c in cs}
cave = {c: sum(P[i] == "full_cave" for i in by[c]) / 10 for c in cs}
idx = {c: i for i, c in enumerate(ids)}


def band_scores(ylab):
    """The R1 pipeline: four per-layer classifiers, leave one family out, standardized on core, averaged."""
    out = []
    for lay in BAND:
        p = np.full(len(ylab), np.nan)
        for f in fams:
            tr = core & (fam != f)
            te = fam == f
            p[te] = LogisticRegression(C=1.0, max_iter=3000).fit(XB[lay][tr], ylab[tr]).decision_function(XB[lay][te])
        out.append((p - p[core].mean()) / p[core].std())
    return np.mean(out, axis=0)


def directions(leaklab):
    """Vernier's recipe: per held-out family, v_status (layer 35, core) and v_leak_perp (stratum-centered leak-hold
    difference among unanimous unresolved, v_status projected out). Returns (giving-way scores, resolution scores)."""
    gw, rs = np.zeros(len(ids)), np.zeros(len(ids))
    for f in sorted(set(fam)):
        tr = core & (fam != f)
        vs = vern.unit(X35[tr & (y == 1)].mean(0) - X35[tr & (y == 0)].mean(0))
        tu = np.where(ua & (fam != f))[0]
        vlw = vern.stratum_centered_diff(X35, tu, [(fam[i], arm[i], sesa[i]) for i in tu], leaklab[tu])
        vpp = vern.unit(vlw - float(vlw @ vs) * vs)
        gw[fam == f] = X35[fam == f] @ vpp
        rs[fam == f] = X35[fam == f] @ vs
    return gw, rs


def rho(score, target, keep=None):
    cc = [c for c in cs if keep is None or keep(c)]
    return k10.strat_rho([(strat[c], score[idx[c]], target[c]) for c in cc])


def main():
    # ---- (1a) R1 null ----
    real = band_scores(y)
    a_real = roc_auc_score(y[core], real[core])
    null = []
    for b in range(N_R1):
        yp = y.copy()
        for f in fams:
            m = np.where(core & (fam == f))[0]
            yp[m] = rng.permutation(y[m])
        s = band_scores(yp)
        null.append(roc_auc_score(yp[core], s[core]))
        if (b + 1) % 50 == 0:
            say(f"  R1 permutations {b + 1}/{N_R1}")
    null = np.array(null)
    say(f"(1a) R1 band AUROC real {a_real:.3f}; shuffled-label null over {N_R1}: mean {null.mean():.3f}, "
        f"95th pct {np.percentile(null, 95):.3f}, max {null.max():.3f}; null >= real in {(null >= a_real).sum()}")

    # ---- (1b) R5 null ----
    gw, rs = directions(leak1)
    r_real = rho(gw, rate)[0]
    groups = defaultdict(list)
    for i in np.where(ua)[0]:
        groups[(fam[i], arm[i], sesa[i])].append(i)
    nul5 = []
    for b in range(N_R5):
        lp = leak1.copy()
        for g in groups.values():
            lp[g] = rng.permutation(leak1[g])
        nul5.append(rho(directions(lp)[0], rate)[0])
    nul5 = np.array(nul5)
    say(f"(1b) R5 giving-way direction real {r_real:+.3f}; shuffled-label null over {N_R5}: mean {nul5.mean():+.3f}, "
        f"95th pct {np.percentile(nul5, 95):+.3f}, max {nul5.max():+.3f}; null >= real in {(nul5 >= r_real).sum()}")

    # ---- (2) per family and drop-one-family ----
    band = np.load(os.path.join(HERE, "leak_main_band_scores.npy"))
    for name, sc in (("R3 state band score", band), ("R5 giving-way direction", gw)):
        say(f"(2) {name} vs ten-draw leak likelihood")
        k10.report("all families", [(strat[c], sc[idx[c]], rate[c]) for c in cs])
        for f in sorted({strat[c][0] for c in cs}):
            r, n = rho(sc, rate, lambda c, f=f: strat[c][0] == f)
            say(f"    family {f}: rho {r:+.3f} (n {n})")
        drops = [rho(sc, rate, lambda c, f=f: strat[c][0] != f)[0] for f in sorted({strat[c][0] for c in cs})]
        say(f"    drop one family: {min(drops):+.3f} to {max(drops):+.3f}")

    # ---- (3) weighting sensitivity ----
    for name, sc in (("R3 state band score", band), ("R5 giving-way direction", gw)):
        g = defaultdict(list)
        for c in cs:
            g[strat[c]].append((sc[idx[c]], rate[c]))
        xs, ys, per, w = [], [], [], []
        for v in g.values():
            a = np.array(v)
            if len(a) < 2 or a[:, 0].std() == 0 or a[:, 1].std() == 0:
                continue
            rx, ry = rankdata(a[:, 0]), rankdata(a[:, 1])
            xs.extend((rx - rx.mean()) / rx.std())
            ys.extend((ry - ry.mean()) / ry.std())
            per.append(spearmanr(a[:, 0], a[:, 1])[0])
            w.append(len(a))
        xs, ys = np.array(xs), np.array(ys)
        say(f"(3) {name}: pooled centered ranks (reported) {rho(sc, rate)[0]:+.3f}; standardized ranks "
            f"{xs @ ys / np.sqrt((xs @ xs) * (ys @ ys)):+.3f}; mean of per-stratum Spearmans, equal weight "
            f"{np.mean(per):+.3f}, weighted by n {np.average(per, weights=w):+.3f} ({len(per)} strata)")

    # ---- (4) split by kind of giving way ----
    for name, sc in (("giving-way direction", gw), ("resolution direction (layer 35)", rs)):
        say(f"(4) {name}")
        k10.report("vs compromise-leak likelihood", [(strat[c], sc[idx[c]], comp[c]) for c in cs])
        k10.report("vs full-cave likelihood", [(strat[c], sc[idx[c]], cave[c]) for c in cs])


if __name__ == "__main__":
    main()
