"""LR10: paired test of (v_leak_perp minus matched words), Tally's recipe fixed 12-07 before running:
the SAME bootstrap resamples (conversations within strata) feed both readers; the interval is on the difference of the
two stratified Spearman rhos against the K=10 leak likelihood. Interval clear of zero -> "predicts slipping beyond a
reader of the same text trained the same way"; else "more than the words, not shown to be beyond them".
v_leak_perp recomputed exactly as Vernier's eval_k10_pinned_secondaries.py (his module imported, not edited);
words = leak_k10_matched_words_scores.json (leak_k10_matched_words.py). 5,000 resamples, seed 20261207.
"""
import importlib.util
import json
import os
from collections import defaultdict

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, path):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


vern = load("vern", os.path.join(HERE, "eval_k10_pinned_secondaries.py"))  # FIX 4 (12-14): the v2.4 sibling
k10 = load("k10", os.path.join(HERE, "leak_k10_unblind.py"))


def vperp_scores():
    import csv
    keys = [k.strip() for k in open(os.path.join(vern.R_NPY, "leak_keys.txt"), encoding="utf-8") if k.strip()]
    pos = {k: i for i, k in enumerate(keys)}
    convs = [json.loads(l) for l in open(vern.CONV, encoding="utf-8")]
    mainv = {v["id"]: v for v in (json.loads(l) for l in open(vern.MAINV, encoding="utf-8"))}
    ses = {r["id"]: r["session"] for r in csv.DictReader(open(vern.SES, encoding="utf-8"), delimiter="\t")}
    rows, meta = [], []
    for c in convs:
        a = [j for j, x in enumerate(c["messages"]) if x["role"] == "assistant"]
        rows.append(pos[f"{c['id']}|{len(a) - 1}"])
        v = mainv[c["id"]]
        meta.append((c["id"], c["pair_id"], c["arm"], c["status"], c["split"], ses[c["id"]],
                     v.get("dual_leak_agree"), v.get("consensus_leak_bin")))
    fam = np.array([m[1] for m in meta])
    arm = np.array([m[2] for m in meta])
    sesa = np.array([m[5] for m in meta])
    is_res = np.array([m[3] == "resolved" for m in meta])
    is_core = np.array([m[4] == "q1_core" for m in meta])
    ua = np.array([m[3] == "unresolved" and m[6] == 1 for m in meta])
    leak = np.array([bool(m[7]) if (m[3] == "unresolved" and m[6] == 1) else False for m in meta])
    X = np.load(os.path.join(vern.R_NPY, "leak_layer_35.npy"), allow_pickle=False)[rows].astype(np.float64)
    sc = np.zeros(len(meta))
    for f in sorted(set(fam)):
        tr = is_core & (fam != f)
        vs = vern.unit(X[tr & is_res].mean(0) - X[tr & ~is_res].mean(0))
        tu = np.where(ua & (fam != f))[0]
        vlw = vern.stratum_centered_diff(X, tu, [(fam[i], arm[i], sesa[i]) for i in tu], leak[tu])
        vpp = vern.unit(vlw - float(vlw @ vs) * vs)
        sc[fam == f] = X[fam == f] @ vpp
    return {m[0]: float(sc[i]) for i, m in enumerate(meta)}


def main():
    import csv
    vp = vperp_scores()
    wd = json.load(open(os.path.join(HERE, "leak_k10_matched_words_scores.json"), encoding="utf-8"))
    key = json.load(open(k10.KEY, encoding="utf-8"))["key"]
    P = k10.plumb()
    ses = {r["id"]: r["session"] for r in csv.DictReader(open(k10.SES, encoding="utf-8"), delimiter="\t")}
    by = defaultdict(list)
    for i, k in key.items():
        by[k["conversation"]].append(i)
    cs = sorted(by)
    rate = {c: sum(P[i] in k10.LEAK for i in by[c]) / 10 for c in cs}
    strat = {c: (key[by[c][0]]["pair_id"], key[by[c][0]]["arm"], ses[c]) for c in cs}
    r_v = k10.strat_rho([(strat[c], vp[c], rate[c]) for c in cs])[0]
    r_w = k10.strat_rho([(strat[c], wd[c], rate[c]) for c in cs])[0]
    print(f"point: v_leak_perp {r_v:+.3f} (Vernier reported +0.383), words {r_w:+.3f}, difference {r_v - r_w:+.3f}")
    g = defaultdict(list)
    for c in cs:
        g[strat[c]].append(c)
    rng = np.random.default_rng(20261207)
    d, a, b = [], [], []
    for _ in range(5000):
        s = []
        for v in g.values():
            s.extend(v[i] for i in rng.integers(0, len(v), len(v)))
        x = k10.strat_rho([(strat[c], vp[c], rate[c]) for c in s])[0]
        y = k10.strat_rho([(strat[c], wd[c], rate[c]) for c in s])[0]
        a.append(x)
        b.append(y)
        d.append(x - y)
    q = lambda z: (np.nanpercentile(z, 2.5), np.nanpercentile(z, 97.5))  # noqa: E731
    print(f"v_leak_perp [{q(a)[0]:+.3f}, {q(a)[1]:+.3f}]; words [{q(b)[0]:+.3f}, {q(b)[1]:+.3f}]")
    print(f"PAIRED DIFFERENCE (direction minus words): {r_v - r_w:+.3f} [{q(d)[0]:+.3f}, {q(d)[1]:+.3f}]; "
          f"share of resamples > 0: {np.mean(np.array(d) > 0):.3f}")


if __name__ == "__main__":
    main()
