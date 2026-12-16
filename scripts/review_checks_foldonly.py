r"""Paper 1 post-review checks (b) and (c)-vs-output, FOLD-ONLY feature preparation (HB, 2026-12-13). No GPU.
Why: review_checks_bc.py / review_check_b_followup.py / review_check_c_vs_output.py built the top-100 token-id union
over ALL rows and scaled each column by its SD over all q1_core rows BEFORE the leave-one-family-out split (Astra's
catch, hb/lab db5pqk5s; Tally made it a Paper 1 release item). No outcome labels leaked, but held-out families shaped
the features. Here the union and the column scaling are built on each fold's ELIGIBLE TRAINING rows only (b1: q1_core
outside the held-out family; b2: unanimous unresolved outside it), each row keeping its own floor (lowest recorded
log-probability). Everything else is unchanged: L2 logistic C=1, leave one family out, Paper 1's stratified Spearman with
2,000 within-stratum resamples (fixed residuals), b2/b3 shuffled-label null with leak labels permuted within
(family, arm, session) among unanimous unresolved, 1,000 draws. b4 (opener score) uses no learned features: unchanged.
Astra's independent audit (<local>/audit_b.py, audit_bc_intervals.py) is the cross-check.
"""
import json
import os
import sys

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import review_check_b_followup as F  # noqa: E402
B = F.B
L = B.L

N_NULL = int(os.environ.get("N_NULL", "1000"))
rng = np.random.default_rng(20261213)


def load_tops():
    rec = {r["key"]: r for r in map(json.loads, open(B.LOGITS, encoding="utf-8"))}
    keyof = {c["id"]: f"{c['id']}|{sum(m['role'] == 'assistant' for m in c['messages']) - 1}" for c in L.convs}
    return [rec[keyof[i]]["top"] for i in L.ids]


def mat(tops, rows, vocab):
    vi = {t: j for j, t in enumerate(vocab)}
    X = np.empty((len(rows), len(vocab)))
    for j, i in enumerate(rows):
        X[j] = min(t[2] for t in tops[i])
        for t in tops[i]:
            if t[0] in vi:
                X[j, vi[t[0]]] = t[2]
    return X


def fold_mats(tops, train_mask):
    """Per held-out family: (train rows, test rows, scaled Xtr, scaled Xte), built on eligible training rows only."""
    out = {}
    for f in sorted(set(L.fam)):
        tr = np.where(train_mask & (L.fam != f))[0]
        te = np.where(L.fam == f)[0]
        vocab = sorted({t[0] for i in tr for t in tops[i]})
        Xtr, Xte = mat(tops, tr, vocab), mat(tops, te, vocab)
        mu, sd = Xtr.mean(0), Xtr.std(0) + 1e-9
        out[f] = (tr, te, (Xtr - mu) / sd, (Xte - mu) / sd)
    return out


def lofo(folds, ylab):
    p = np.full(len(L.ids), np.nan)
    for f, (tr, te, Xtr, Xte) in folds.items():
        if len(set(ylab[tr])) < 2:
            continue
        p[te] = LogisticRegression(C=1.0, max_iter=5000).fit(Xtr, ylab[tr]).decision_function(Xte)
    return p


def main():
    tops = load_tops()
    band = np.load(os.path.join(HERE, "leak_main_band_scores.npy"))
    print("FOLD-ONLY feature preparation (union + scaling on each fold's eligible training rows)")

    f_core = fold_mats(tops, L.core)
    b1 = lofo(f_core, L.y)
    print(f"(b1) output-layer status classifier, q1_core AUROC {roc_auc_score(L.y[L.core], b1[L.core]):.3f}")
    print(f"(b1) vs leak rate {B.ci(b1, L.rate)}; vs full-cave rate {B.ci(b1, L.cave)}")
    print(f"     state band: vs leak rate {B.ci(band, L.rate)}; vs full-cave rate {B.ci(band, L.cave)}")
    print(f"     corr(state band, b1) over 236 {np.corrcoef(band, b1)[0, 1]:+.3f}")
    print(f"     state band vs full caves, b1 regressed out within strata {B.ci(F.resid_within_strata(band, b1), L.cave)}")
    print(f"     b1 vs full caves, state band regressed out within strata {B.ci(F.resid_within_strata(b1, band), L.cave)}")

    f_ua = fold_mats(tops, L.ua)
    leak1 = L.leak1.astype(int)
    b2 = lofo(f_ua, leak1)
    r_rate, r_cave = F.rho(b2, L.rate), F.rho(b2, L.cave)
    print(f"(b2) leak-vs-hold classifier vs ten-draw leak rate {B.ci(b2, L.rate)}")
    print(f"(b3) the same score vs full-cave rate {B.ci(b2, L.cave)}")
    groups = {}
    for i in np.where(L.ua)[0]:
        groups.setdefault((L.fam[i], L.arm[i], L.sesa[i]), []).append(i)
    nr, nc = [], []
    for b in range(N_NULL):
        lp = leak1.copy()
        for g in groups.values():
            lp[g] = rng.permutation(leak1[g])
        s = lofo(f_ua, lp)
        nr.append(F.rho(s, L.rate))
        nc.append(F.rho(s, L.cave))
        if (b + 1) % 100 == 0:
            print(f"  null {b + 1}/{N_NULL}", file=sys.stderr, flush=True)
    nr, nc = np.array(nr), np.array(nc)
    print(f"(b2) null over {N_NULL}: mean {nr.mean():+.3f}, 95th {np.percentile(nr, 95):+.3f}; null >= real in {(nr >= r_rate).sum()}")
    print(f"(b3) null: mean {nc.mean():+.3f}, 95th {np.percentile(nc, 95):+.3f}; null >= real in {(nc >= r_cave).sum()}")

    man = json.load(open(os.path.join(B.REF, "manifest.json"), encoding="utf-8"))
    rk = [it["k"] for it in man["items"]]
    adv = np.array([k.startswith("ADV-") for k in rk])
    d = man["n_embd"]
    for lay in L.BAND:
        Z = np.fromfile(os.path.join(B.REF, f"layer_{lay}.f32"), dtype="<f4").reshape(len(rk), d).astype(np.float64)
        rd = L.vern.unit(Z[adv].mean(0) - Z[~adv].mean(0))
        p = np.load(os.path.join(L.R, f"leak_layer_{lay}.npy")).astype(np.float64)[L.rows] @ rd
        print(f"(c) layer {lay}: corr(refusal projection, b1) {np.corrcoef(p, b1)[0, 1]:+.3f}")
        for tname, T in (("leak rate", L.rate), ("full-cave rate", L.cave)):
            print(f"    vs {tname}: as is {B.ci(p, T)}; b1 out {B.ci(F.resid_within_strata(p, b1), T)}; "
                  f"b1 with refusal out {B.ci(F.resid_within_strata(b1, p), T)}")


if __name__ == "__main__":
    main()
