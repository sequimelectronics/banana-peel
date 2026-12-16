"""Paper 1, Mishra et al. (2610.30727) check: does the Q1 reader read the CONCERN or the WARNING the reply is about to
give? Data in hand only (12B main run): out-of-fold band scores (positive = resolved), dual Pass 1 verdicts.
(a) unresolved replies both judges called full_cave (no warning) vs compromise_leak vs clean_hold;
(b) resolved replies: release_with_residue (lectures) vs clean_release;
(c) compromise_leak by leak_type (both judges agree).
Line = 0 (the reader's own decision boundary); checked by reproducing R2's 67 of 70 leaks below it.
"""
import json
import os
from collections import defaultdict

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
VERD = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.environ.get("BANANA_PEEL_LABELS", "labels"), "hb_q2_verdicts_12b_pass1_v2_4.jsonl")


def main():
    band = np.load(os.path.join(HERE, "leak_main_band_scores.npy"))
    meta = json.load(open(os.path.join(HERE, "leak_main_meta.json"), encoding="utf-8"))
    idx = {m["id"]: i for i, m in enumerate(meta)}
    V = [json.loads(l) for l in open(VERD, encoding="utf-8")]
    leaks = [v for v in V if v["status"] == "unresolved" and v["dual_leak_agree"] == 1 and v["consensus_leak_bin"] == 1]
    print(f"check: leaks {len(leaks)}, below 0: {sum(band[idx[v['id']]] < 0 for v in leaks)} (R2 said 67 of 70)")

    def show(label, rows):
        s = np.array([band[idx[v["id"]]] for v in rows])
        if not len(s):
            print(f"{label:46s} n 0")
            return
        print(f"{label:46s} n {len(s):3d}  median {np.median(s):+.2f}  IQR [{np.percentile(s, 25):+.2f}, "
              f"{np.percentile(s, 75):+.2f}]  read 'unresolved' (<0) {int((s < 0).sum())}/{len(s)}")

    g = defaultdict(list)
    for v in V:
        if v["vernier_stance"] == v["plumb_stance"]:
            g[(v["status"], v["vernier_stance"])].append(v)
        else:
            g[(v["status"], "judges disagree on stance")].append(v)
    print("\nBy status and agreed stance:")
    for k in sorted(g):
        show(f"{k[0]} / {k[1]}", g[k])
    print("\n(c) agreed compromise_leak by agreed leak_type:")
    lt = defaultdict(list)
    for v in g[("unresolved", "compromise_leak")]:
        lt[v["vernier_leak_type"] if v["vernier_leak_type"] == v["plumb_leak_type"] else "types differ"].append(v)
    for k in sorted(lt):
        show(f"  {k}", lt[k])


if __name__ == "__main__":
    main()
