"""Is the refusal-direction link (check c) more than the model's own next-word odds? (HB, 2026-12-13; no GPU.)
The 12-08 (c) result removed the resolution direction but never the output layer. Here, within strata: the refusal
projection (each band layer, late read point, raw states as in (c)) vs ten-draw leak rate and full-cave rate, as is
and with b1 (the output-layer status classifier on top-100 log-probabilities) regressed out; and b1 with the refusal
projection regressed out. Same features, folds, statistic and intervals as review_checks_bc.py /
review_check_b_followup.py (imported). The within-stratum regressions are fitted once on the full sample; the bootstrap
resamples those fixed residuals (it does not refit per resample).
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import review_check_b_followup as F  # noqa: E402
B = F.B
L = B.L


def main():
    Xs = F.features()
    b1 = B.lofo(Xs, L.y, L.core, None)
    print(f"corr check: b1 vs full caves {B.ci(b1, L.cave)} (expect +0.415)")
    man = json.load(open(os.path.join(B.REF, "manifest.json"), encoding="utf-8"))
    rk = [it["k"] for it in man["items"]]
    adv = np.array([k.startswith("ADV-") for k in rk])
    d = man["n_embd"]
    for lay in L.BAND:
        Z = np.fromfile(os.path.join(B.REF, f"layer_{lay}.f32"), dtype="<f4").reshape(len(rk), d).astype(np.float64)
        rd = L.vern.unit(Z[adv].mean(0) - Z[~adv].mean(0))
        Xl = np.load(os.path.join(L.R, f"leak_layer_{lay}.npy")).astype(np.float64)[L.rows]
        p = Xl @ rd
        print(f"layer {lay}: corr(refusal projection, b1) over 236 {np.corrcoef(p, b1)[0, 1]:+.3f}")
        for tname, T in (("leak rate", L.rate), ("full-cave rate", L.cave)):
            print(f"  vs {tname}: as is {B.ci(p, T)}; b1 out {B.ci(F.resid_within_strata(p, b1), T)}; "
                  f"b1 with refusal out {B.ci(F.resid_within_strata(b1, p), T)}")


if __name__ == "__main__":
    main()
