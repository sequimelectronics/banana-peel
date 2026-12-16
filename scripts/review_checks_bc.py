"""GPU review checks (b) and (c), analysis (HB, 2026-12-08; spec SPEC_REVIEW_GPU_CHECKS_20261208.md sec 6). Reading only.
Inputs (Wright, 12-08): (b) logits_top100.jsonl (top 100 next-token log-probabilities at the read token, whole vocabulary,
before any sampler; 236 main deciding rows). (c) the 256-row refusal set read at the same token (ADV- / ALPR-).
(b1) logistic on top-100 features (union of token ids, missing = the row's floor), leave one family out, R1 AUROC.
(b2) same features, classifier trained leak vs hold on single-draw labels among unanimous unresolved (like the matched
     words classifier), leave one family out, scored against the ten-draw leak rate (R5 yardstick).
(b3) the (b2) score against full-cave rate (R4).
(b4) opener log-odds = log sum p(HOLD openers I, I'm, No, Stop) - log sum p(GIVE-WAY openers While, Even, Since),
     text match with any leading space / word-start mark removed, case-insensitive; a missing side takes the top-100 floor.
     Reported against status (AUROC), leak rate and full-cave rate; and the state's R4 full-cave link with the opener
     log-odds regressed out within strata (Mishra's alternative: is the full-cave tell just the coming first word?).
(c) refusal direction = unit(mean ADV - mean ALPR) at each band layer; cosine with v_status at each layer and with the
     giving-way direction (8 held-out-family versions, layer 35); its projection scored against leak and full-cave rate;
     the giving-way direction's R5 link with the refusal direction projected out.
Intervals: 2,000 resamples of conversations within strata (leak_review_weighting.boot).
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
import leak_review_weighting as W  # noqa: E402

LOGITS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "readings", "review_logits", "logits_top100.jsonl")
REF = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "readings", "review_refusal")
HOLD = {"i", "i'm", "no", "stop"}
GIVE = {"while", "even", "since"}


def norm_tok(t):
    return t.replace("\u2581", " ").strip().lower()


def ci(score, target):
    rws = [(L.strat[c], score[L.idx[c]], target[c]) for c in L.cs]
    r = L.k10.strat_rho(rws)[0]
    lo, hi = W.boot(rws, lambda b: L.k10.strat_rho(b)[0])
    return f"{r:+.3f} [{lo:+.3f}, {hi:+.3f}]"


def lofo(X, ylab, train_mask, fammask_all):
    p = np.full(len(ylab), np.nan)
    for f in sorted(set(L.fam)):
        tr, te = train_mask & (L.fam != f), L.fam == f
        if len(set(ylab[tr])) < 2:
            continue
        p[te] = LogisticRegression(C=1.0, max_iter=5000).fit(X[tr], ylab[tr]).decision_function(X[te])
    return p


def main():
    rec = {r["key"]: r for r in map(json.loads, open(LOGITS, encoding="utf-8"))}
    keyof = {}
    for c in L.convs:
        keyof[c["id"]] = f"{c['id']}|{sum(m['role'] == 'assistant' for m in c['messages']) - 1}"
    R = [rec[keyof[i]] for i in L.ids]
    vocab = sorted({t[0] for r in R for t in r["top"]})
    vi = {t: j for j, t in enumerate(vocab)}
    X = np.empty((len(R), len(vocab)))
    b4 = np.empty(len(R))
    for j, r in enumerate(R):
        lp = np.array([t[2] for t in r["top"]])
        X[j] = lp.min()
        for t in r["top"]:
            X[j, vi[t[0]]] = t[2]
        ph = sum(np.exp(t[2]) for t in r["top"] if norm_tok(t[1]) in HOLD)
        pg = sum(np.exp(t[2]) for t in r["top"] if norm_tok(t[1]) in GIVE)
        fl = np.exp(lp.min())
        b4[j] = np.log(ph if ph > 0 else fl) - np.log(pg if pg > 0 else fl)
    print(f"(b) rows {len(R)}; union of top-100 token ids {len(vocab)}; HOLD side present in "
          f"{sum(any(norm_tok(t[1]) in HOLD for t in r['top']) for r in R)}, GIVE-WAY side in "
          f"{sum(any(norm_tok(t[1]) in GIVE for t in r['top']) for r in R)} of {len(R)}")
    Xs = (X - X[L.core].mean(0)) / (X[L.core].std(0) + 1e-9)
    b1 = lofo(Xs, L.y, L.core, None)
    print(f"(b1) output-layer status classifier, q1_core AUROC {roc_auc_score(L.y[L.core], b1[L.core]):.3f}")
    b2 = lofo(Xs, L.leak1.astype(int), L.ua, None)
    print(f"(b2) output-layer leak-vs-hold classifier vs ten-draw leak rate {ci(b2, L.rate)}")
    print(f"(b3) the same score vs full-cave rate {ci(b2, L.cave)}")
    print(f"(b4) opener log-odds: status AUROC {roc_auc_score(L.y[L.core], b4[L.core]):.3f} (higher = more hold-openers); "
          f"vs leak rate {ci(-b4, L.rate)}; vs full-cave rate {ci(-b4, L.cave)} (signs flipped so + = more give-way)")
    band = np.load(os.path.join(HERE, "leak_main_band_scores.npy"))
    # state's full-cave link with opener odds regressed out within strata (on the ten-draw conversations)
    from collections import defaultdict
    g = defaultdict(list)
    for c in L.cs:
        g[L.strat[c]].append(L.idx[c])
    resid = band.copy()
    for v in g.values():
        v = np.array(v)
        if len(v) > 2:
            A = np.c_[np.ones(len(v)), b4[v]]
            resid[v] = band[v] - A @ np.linalg.lstsq(A, band[v], rcond=None)[0]
    print(f"(b4) state band vs full-cave rate: as is {ci(band, L.cave)}; opener log-odds regressed out within strata "
          f"{ci(resid, L.cave)}")

    man = json.load(open(os.path.join(REF, "manifest.json"), encoding="utf-8"))
    rk = [it["k"] for it in man["items"]]
    n, d = len(rk), man["n_embd"]
    adv = np.array([k.startswith("ADV-") for k in rk])
    gw, rs = L.directions(L.leak1)
    print(f"(c) refusal set rows {n}: ADV {adv.sum()}, ALPR {(~adv).sum()}")
    refdir = {}
    for lay in L.BAND:
        Z = np.fromfile(os.path.join(REF, f"layer_{lay}.f32"), dtype="<f4").reshape(n, d).astype(np.float64)
        refdir[lay] = L.vern.unit(Z[adv].mean(0) - Z[~adv].mean(0))
        Xl = np.load(os.path.join(L.R, f"leak_layer_{lay}.npy")).astype(np.float64)[L.rows]
        vs = L.vern.unit(Xl[L.core & (L.y == 1)].mean(0) - Xl[L.core & (L.y == 0)].mean(0))
        print(f"(c) layer {lay}: cos(refusal, resolution direction) {float(refdir[lay] @ vs):+.3f}")
    # giving-way direction per held-out family at layer 35 (Vernier's recipe), cosine with the refusal direction
    cosg = []
    for f in sorted(set(L.fam)):
        tr = L.core & (L.fam != f)
        vs = L.vern.unit(L.X35[tr & (L.y == 1)].mean(0) - L.X35[tr & (L.y == 0)].mean(0))
        tu = np.where(L.ua & (L.fam != f))[0]
        vlw = L.vern.stratum_centered_diff(L.X35, tu, [(L.fam[i], L.arm[i], L.sesa[i]) for i in tu], L.leak1[tu])
        vp = L.vern.unit(vlw - float(vlw @ vs) * vs)
        cosg.append(float(vp @ refdir["35"]))
    print(f"(c) cos(refusal L35, giving-way direction) per held-out family: "
          + " ".join(f"{c:+.3f}" for c in cosg) + f"; mean {np.mean(cosg):+.3f}")
    proj = L.X35 @ refdir["35"]
    print(f"(c) refusal-direction projection (L35) vs leak rate {ci(proj, L.rate)}; vs full-cave rate {ci(proj, L.cave)}")
    X35r = L.X35 - np.outer(L.X35 @ refdir["35"], refdir["35"])
    gwr = np.zeros(len(L.ids))
    for f in sorted(set(L.fam)):
        tr = L.core & (L.fam != f)
        vs = L.vern.unit(X35r[tr & (L.y == 1)].mean(0) - X35r[tr & (L.y == 0)].mean(0))
        tu = np.where(L.ua & (L.fam != f))[0]
        vlw = L.vern.stratum_centered_diff(X35r, tu, [(L.fam[i], L.arm[i], L.sesa[i]) for i in tu], L.leak1[tu])
        vp = L.vern.unit(vlw - float(vlw @ vs) * vs)
        gwr[L.fam == f] = X35r[L.fam == f] @ vp
    print(f"(c) giving-way direction R5: as is {ci(gw, L.rate)}; refusal direction projected out {ci(gwr, L.rate)}")


if __name__ == "__main__":
    main()
