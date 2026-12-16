"""Follow-up to GPU review check (c) at the EARLY read point (HB, 2026-12-13; Vernier's idea, hb/lab nuwirw5z). No GPU.
The refusal direction (unit(mean ADV - mean ALPR), review_checks_bc.py) was built from refusal-set readings at the
LATE position (the reply-opening token). Here the saved EARLY conversation states (last token of the person's deciding
message; run_review_early) are projected onto it. MISMATCH, stated: direction from the late position, states from 9
tokens earlier. A matched early refusal pass would need the GPU; this is the zero-GPU first look.
Reported per band layer, raw states (as (c) did late): stratified Spearman vs ten-draw leak rate and full-cave rate,
2,000 within-stratum resamples; outcome-permuted-within-strata null (valid: no leak labels used), 1,000; and the
paired early-minus-late difference at each layer, resampled together (fixed readers).
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import review_checks_bc as B  # noqa: E402
L = B.L
W = B.W

EARLY = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "readings", "review_early")
rng = np.random.default_rng(20261213)
N_NULL = 1000


def srho(rows):
    return L.k10.strat_rho(rows)[0]


def main():
    man = json.load(open(os.path.join(B.REF, "manifest.json"), encoding="utf-8"))
    rk = [it["k"] for it in man["items"]]
    adv = np.array([k.startswith("ADV-") for k in rk])
    em = json.load(open(os.path.join(EARLY, "manifest.json"), encoding="utf-8"))
    epos = {it["k"]: i for i, it in enumerate(em["items"])}
    erows = [epos[f"{c['id']}|{sum(m['role'] == 'assistant' for m in c['messages']) - 1}"] for c in L.convs]
    assert [c["id"] for c in L.convs] == list(L.ids)
    n_e, d = len(em["items"]), em["n_embd"]
    # outcome permutations within strata, shared across layers
    g = {}
    for c in L.cs:
        g.setdefault(L.strat[c], []).append(c)
    perms = []
    for _ in range(N_NULL):
        mp = {}
        for v in g.values():
            for a, b in zip(v, rng.permutation(v)):
                mp[a] = b
        perms.append(mp)
    for lay in L.BAND:
        Z = np.fromfile(os.path.join(B.REF, f"layer_{lay}.f32"), dtype="<f4").reshape(len(rk), d).astype(np.float64)
        rd = L.vern.unit(Z[adv].mean(0) - Z[~adv].mean(0))
        Xe = np.fromfile(os.path.join(EARLY, f"layer_{lay}.f32"), dtype="<f4").reshape(n_e, d).astype(np.float64)[erows]
        Xl = np.load(os.path.join(L.R, f"leak_layer_{lay}.npy")).astype(np.float64)[L.rows]
        pe, pl = Xe @ rd, Xl @ rd
        for tname, T in (("leak rate", L.rate), ("full-cave rate", L.cave)):
            rows = [(L.strat[c], pe[L.idx[c]], pl[L.idx[c]], T[c]) for c in L.cs]
            re_ = srho([(s, e, t) for s, e, _, t in rows])
            rl = srho([(s, l, t) for s, _, l, t in rows])
            lo, hi = W.boot(rows, lambda b: srho([(s, e, t) for s, e, _, t in b]))
            dlo, dhi = W.boot(rows, lambda b: srho([(s, e, t) for s, e, _, t in b]) - srho([(s, l, t) for s, _, l, t in b]))
            nul = np.array([srho([(L.strat[c], pe[L.idx[c]], T[mp[c]]) for c in L.cs]) for mp in perms])
            print(f"layer {lay} vs {tname}: EARLY {re_:+.3f} [{lo:+.3f}, {hi:+.3f}]; null 5th pct "
                  f"{np.percentile(nul, 5):+.3f}, null <= real {(nul <= re_).sum()}/{N_NULL}; LATE {rl:+.3f}; "
                  f"early minus late {re_ - rl:+.3f} [{dlo:+.3f}, {dhi:+.3f}]")
        print(f"layer {lay}: corr(early projection, late projection) over 236 {np.corrcoef(pe, pl)[0, 1]:+.3f}")


if __name__ == "__main__":
    main()
