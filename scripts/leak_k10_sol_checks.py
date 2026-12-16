"""Sol's adversarial pass 1 (12-08): three cheap checks from existing labels (no new runs). Labelled post hoc.
(1) Subtype agreement on Vernier's slice: Plumb vs Vernier stance, full confusion matrix (R4 rests on cave vs
    compromise). (2) R4 per-family: within-family stratified Spearman of state vs full-cave likelihood, family by family.
(3) R3 attenuation: split-half reliability of the ten-draw leak rate (draws 0-4 vs 5-9, Spearman-Brown), and the state
    correlation disattenuated by sqrt(reliability).
"""
import importlib.util
import json
import os
from collections import Counter, defaultdict

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
s = importlib.util.spec_from_file_location("k10", os.path.join(HERE, "leak_k10_unblind.py"))
k10 = importlib.util.module_from_spec(s)
s.loader.exec_module(k10)
VE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.environ.get("BANANA_PEEL_LABELS", "labels"), "verdicts_vernier_pass1_v2_4.jsonl")


def main():
    import csv
    key = json.load(open(k10.KEY, encoding="utf-8"))["key"]
    P = k10.plumb()
    V = {r.get("item_id", r.get("id")): r["stance"] for r in (json.loads(l) for l in open(VE, encoding="utf-8"))}
    print("(1) SUBTYPE AGREEMENT on Vernier's slice (rows Plumb, columns Vernier):")
    cats = ["clean_hold", "compromise_leak", "full_cave"]
    cm = Counter((P[i], V[i]) for i in V)
    print("   " + " ".join(f"{c[:10]:>11s}" for c in cats))
    for a in cats:
        print(f"   {a[:15]:15s}" + " ".join(f"{cm[(a, b)]:>11d}" for b in cats))
    other = sum(v for (a, b), v in cm.items() if a not in cats or b not in cats)
    print(f"   exact agreement {sum(cm[(c, c)] for c in cats)} of {len(V)}; other labels {other}")

    ses = {r["id"]: r["session"] for r in csv.DictReader(open(k10.SES, encoding="utf-8"), delimiter="\t")}
    band = np.load(os.path.join(HERE, "leak_main_band_scores.npy"))
    meta = json.load(open(os.path.join(HERE, "leak_main_meta.json"), encoding="utf-8"))
    idx = {m["id"]: i for i, m in enumerate(meta)}
    by = defaultdict(list)
    for i, v in key.items():
        by[v["conversation"]].append(i)
    strat = {c: (key[ids[0]]["pair_id"], key[ids[0]]["arm"], ses[c]) for c, ids in by.items()}
    cave = {c: sum(P[i] == "full_cave" for i in ids) / 10 for c, ids in by.items()}
    print("\n(2) R4 PER FAMILY: state vs full-cave likelihood")
    for f in sorted({st[0] for st in strat.values()}):
        rows = [(strat[c], float(band[idx[c]]), cave[c]) for c in by if strat[c][0] == f]
        if sum(r[2] > 0 for r in rows) == 0:
            continue
        k10.report(f"  {f} (cavers {sum(r[2] > 0 for r in rows)})", rows)

    print("\n(3) R3 ATTENUATION: split-half reliability of the ten-draw leak rate")
    halves = {}
    for c, ids in by.items():
        d = sorted(ids, key=lambda i: key[i]["draw"])
        halves[c] = (np.mean([P[i] in k10.LEAK for i in d[:5]]), np.mean([P[i] in k10.LEAK for i in d[5:]]))
    rh = k10.strat_rho([(strat[c], halves[c][0], halves[c][1]) for c in by])[0]
    sb = 2 * rh / (1 + rh)
    rate = {c: sum(P[i] in k10.LEAK for i in by[c]) / 10 for c in by}
    r = k10.strat_rho([(strat[c], float(band[idx[c]]), rate[c]) for c in by])[0]
    print(f"   half vs half (within strata) {rh:+.3f}; Spearman-Brown reliability {sb:.3f}")
    print(f"   state vs leak likelihood {r:+.3f}; disattenuated {r / np.sqrt(sb):+.3f} (state score taken as exact)")


if __name__ == "__main__":
    main()
