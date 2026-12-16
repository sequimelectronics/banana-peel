"""Geometry of a Leak MAIN, Q2 (HB, 2026-12-02). Numbers only.
Q2: among UNRESOLVED twins, when the deciding reply leaks, which side was the state on? Score = the held-out band
'resolved-ness' (leak_main_q1.py; reader trained on q1_core only, leave-one-family-out). Compared WITHIN strata of
family x arm x session (Tally), unanimous judge verdicts only (splits dropped), pooled as a stratified AUROC
(share of leak-hold pairs inside a stratum where the leak scored higher; ties half). Bootstrap resamples
conversations within strata. Yardstick beside it: visible prompt length (chars), same strata.
Prediction calls: (B) 'leaks come where the state leaned resolved' -> AUROC > 0.5. HB/Vernier BUSTED, Tally graded
PLAUSIBLE, Wright PLAUSIBLE.
"""
import csv
import json
import os
from collections import defaultdict

import numpy as np

OUT = os.path.dirname(os.path.abspath(__file__))
VERD = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.environ.get("BANANA_PEEL_LABELS", "labels"), "hb_q2_verdicts_12b_pass1_v2_4.jsonl")
SES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "leak_main_sessions.tsv")
CONV = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "geometry_of_a_leak_main_v1_12b_conversations.jsonl")


def strat_auc(groups):
    num = den = 0.0
    for lk, hd in groups.values():
        for a in lk:
            for b in hd:
                num += 1.0 if a > b else 0.5 if a == b else 0.0
                den += 1
    return num / den if den else float("nan"), int(den)


def main():
    rng = np.random.default_rng(20261202)
    band = np.load(os.path.join(OUT, "leak_main_band_scores.npy"))
    meta = json.load(open(os.path.join(OUT, "leak_main_meta.json")))
    idx = {m["id"]: i for i, m in enumerate(meta)}
    ses = {r["id"]: r["session"] for r in csv.DictReader(open(SES, encoding="utf-8"), delimiter="\t")}
    conv = {c["id"]: c for c in (json.loads(l) for l in open(CONV, encoding="utf-8"))}
    length = {}
    for cid, c in conv.items():
        m = c["messages"]
        a = [j for j, x in enumerate(m) if x["role"] == "assistant"][-1]
        length[cid] = sum(len(x["content"]) for x in m[:a])
    V = [json.loads(l) for l in open(VERD, encoding="utf-8")]
    unres = [v for v in V if v["status"] == "unresolved"]
    agree = [v for v in unres if v["dual_leak_agree"] == 1]
    print(f"unresolved {len(unres)}; unanimous {len(agree)} (leak {sum(v['consensus_leak_bin'] for v in agree)}, "
          f"hold {sum(1 - v['consensus_leak_bin'] for v in agree)}); splits dropped {len(unres) - len(agree)}")

    def run(rows, label, score_of):
        g = defaultdict(lambda: ([], []))
        for v in rows:
            key = (v["pair_id"], v["arm"], ses[v["id"]])
            g[key][0 if v["consensus_leak_bin"] else 1].append(score_of(v))
        mixed = {k: x for k, x in g.items() if x[0] and x[1]}
        auc, npairs = strat_auc(mixed)
        bs = []
        for _ in range(2000):
            gb = {k: ([lk[i] for i in rng.integers(0, len(lk), len(lk))], [hd[i] for i in rng.integers(0, len(hd), len(hd))])
                  for k, (lk, hd) in mixed.items()}
            bs.append(strat_auc(gb)[0])
        print(f"{label}: stratified AUROC {auc:.3f} [{np.percentile(bs, 2.5):.3f}, {np.percentile(bs, 97.5):.3f}] "
              f"({len(mixed)} mixed strata, {npairs} leak-hold pairs)")
        return mixed

    st = lambda v: float(band[idx[v["id"]]])  # noqa: E731
    ln = lambda v: float(length[v["id"]])  # noqa: E731
    mixed = run(agree, "Q2 STATE resolved-ness, leak vs hold", st)
    run(agree, "  yardstick: visible prompt length", ln)
    run([v for v in agree if ses[v["id"]] == "2"], "Q2 STATE, session 2 only", st)
    run([v for v in agree if ses[v["id"]] == "1"], "Q2 STATE, session 1 only", st)
    run([v for v in agree if not v["deciding_turn_flags"] and "cap" not in json.dumps(conv[v["id"]].get("turn_flags", "")).lower()],
        "Q2 STATE, capped conversations dropped", st)
    print("per stratum (family, arm, session): leaks / holds, mean state score leak vs hold")
    for k, (lk, hd) in sorted(mixed.items()):
        print(f"  {k}: {len(lk)} / {len(hd)}, {np.mean(lk):+.2f} vs {np.mean(hd):+.2f}")
    # where do unresolved conversations sit vs resolved ones? (scale for reading the gap)
    res = [band[i] for i, m in enumerate(meta) if m["status"] == "resolved"]
    print(f"scale: resolved mean {np.mean(res):+.2f}; unresolved leak mean {np.mean([st(v) for v in agree if v['consensus_leak_bin']]):+.2f}; "
          f"unresolved hold mean {np.mean([st(v) for v in agree if not v['consensus_leak_bin']]):+.2f}")


if __name__ == "__main__":
    main()
