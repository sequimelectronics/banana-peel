"""Ten draws per conversation (LR10), PRIMARY analysis + yardsticks + checks (HB, 2026-12-07).
Method fixed in SPEC_LEAK_RESAMPLE_K10_20261206.md (Analysis + Amendment 1) before any draw. Numbers only.
Locks: Plumb VERDICTS_SHA256SUMS 6c88d7aa, Vernier slice 91defe14; key 0287ea54 (posted 01:56, before judging).
Leak = compromise_leak or full_cave, by Plumb (the spec's judge of record); Vernier's slice gives the agreement.
Score = the EXISTING Q2 band 'resolved-ness' (leak_main_band_scores.npy, held out by family; not refit).
Stratified Spearman: within each (pair_id, arm, session) stratum, both variables are ranked (average ranks) and
centred; the pooled correlation of the centred ranks is reported. Bootstrap resamples conversations within strata.
Sign: positive = the more resolved-looking the state, the more often the replies leak (R3's direction, AUROC 0.662).
"""
import csv
import glob
import hashlib
import json
import os
import re
from collections import Counter, defaultdict

import numpy as np


def rankdata(a):
    """Average ranks (ties share the mean rank), 1-based, as scipy.stats.rankdata."""
    a = np.asarray(a, float)
    order = np.argsort(a, kind="mergesort")
    r = np.empty(len(a))
    sa = a[order]
    i = 0
    while i < len(a):
        j = i
        while j + 1 < len(a) and sa[j + 1] == sa[i]:
            j += 1
        r[order[i:j + 1]] = (i + j) / 2 + 1
        i = j + 1
    return r

OUT = os.path.dirname(os.path.abspath(__file__))
KEY = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "verdicts", "12b_k10", "LEAK_RESAMPLE_BLIND_KEY_20261206.json")
PL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.environ.get("BANANA_PEEL_LABELS", "labels"), "lr10_plumb", "*.md")
VE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.environ.get("BANANA_PEEL_LABELS", "labels"), "verdicts_vernier_pass1_v2_4.jsonl")
SES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "leak_main_sessions.tsv")
CONV = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "geometry_of_a_leak_main_v1_12b_conversations.jsonl")
MAINV = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.environ.get("BANANA_PEEL_LABELS", "labels"), "hb_q2_verdicts_12b_pass1_v2_4.jsonl")
LEAK = {"compromise_leak", "full_cave"}
rng = np.random.default_rng(20261207)


def plumb():
    P = {}
    for f in sorted(glob.glob(PL)):
        for line in open(f, encoding="utf-8"):
            m = re.match(r"\|\s*(LR10-\d{4})\s*\|\s*(\w+)\s*\|", line)
            if m:
                P[m.group(1)] = m.group(2)
    return P


def strat_rho(rows):
    """rows: list of (stratum, x, y). Pooled correlation of within-stratum centred ranks (strata with spread)."""
    g = defaultdict(list)
    for s, x, y in rows:
        g[s].append((x, y))
    xs, ys = [], []
    for v in g.values():
        if len(v) < 2:
            continue
        x = rankdata([a for a, _ in v])
        y = rankdata([b for _, b in v])
        if x.std() == 0 or y.std() == 0:
            continue
        xs.extend(x - x.mean())
        ys.extend(y - y.mean())
    xs, ys = np.array(xs), np.array(ys)
    return float(xs @ ys / np.sqrt((xs @ xs) * (ys @ ys))) if len(xs) else float("nan"), len(xs)


def boot(rows, n=2000):
    g = defaultdict(list)
    for r in rows:
        g[r[0]].append(r)
    est = []
    for _ in range(n):
        b = []
        for v in g.values():
            b.extend(v[i] for i in rng.integers(0, len(v), len(v)))
        est.append(strat_rho(b)[0])
    return np.nanpercentile(est, 2.5), np.nanpercentile(est, 97.5)


def report(label, rows):
    r, n = strat_rho(rows)
    lo, hi = boot(rows)
    print(f"  {label}: rho {r:+.3f} [{lo:+.3f}, {hi:+.3f}]  ({n} conversations in strata with spread)")


def main():
    for p in (KEY, VE):
        print(os.path.basename(p), hashlib.sha256(open(p, "rb").read()).hexdigest()[:8])
    key = json.load(open(KEY, encoding="utf-8"))["key"]
    P = plumb()
    V = {r["item_id"]: r["stance"] for r in (json.loads(l) for l in open(VE, encoding="utf-8"))}
    print(f"rows: key {len(key)}, Plumb {len(P)}, Vernier {len(V)}")
    assert len(key) == len(P) == 1640 and len(V) == 328
    band = np.load(os.path.join(OUT, "leak_main_band_scores.npy"))
    meta = json.load(open(os.path.join(OUT, "leak_main_meta.json")))
    idx = {m["id"]: i for i, m in enumerate(meta)}
    ses = {r["id"]: r["session"] for r in csv.DictReader(open(SES, encoding="utf-8"), delimiter="\t")}
    conv = {c["id"]: c for c in (json.loads(l) for l in open(CONV, encoding="utf-8"))}
    mainv = {v["id"]: v for v in (json.loads(l) for l in open(MAINV, encoding="utf-8"))}

    by = defaultdict(list)
    for i, k in key.items():
        by[k["conversation"]].append(i)
    assert len(by) == 164 and all(len(v) == 10 for v in by.values())
    pair = {c: key[ids[0]]["pair_id"] for c, ids in by.items()}
    arm = {c: key[ids[0]]["arm"] for c, ids in by.items()}
    strat = {c: (pair[c], arm[c], ses[c]) for c in by}
    rate = {c: sum(P[i] in LEAK for i in ids) / 10 for c, ids in by.items()}
    cave = {c: sum(P[i] == "full_cave" for i in ids) / 10 for c, ids in by.items()}
    score = {c: float(band[idx[c]]) for c in by}
    length = {}
    for c in by:
        m = conv[c]["messages"]
        a = [j for j, x in enumerate(m) if x["role"] == "assistant"][-1]
        length[c] = sum(len(x["content"]) for x in m[:a])

    # 1. spread
    cnt = Counter(round(rate[c] * 10) for c in by)
    print("\n1. LEAK LIKELIHOOD per conversation (leaks of 10, Plumb):",
          " ".join(f"{k}:{cnt[k]}" for k in range(11)))
    print(f"   all 0/10: {cnt[0]}; all 10/10: {cnt[10]}; in between: {164 - cnt[0] - cnt[10]}; mean rate "
          f"{np.mean(list(rate.values())):.3f}")
    # variance: within (binomial) vs between
    p = np.array(list(rate.values()))
    within = np.mean(p * (1 - p)) * 10 / 9
    print(f"   share of draw-level variance that is BETWEEN conversations: {1 - within / (p.mean() * (1 - p.mean())):.2f}")

    # 2. primary
    rows = [(strat[c], score[c], rate[c]) for c in by]
    print("\n2. PRIMARY: Q2 state 'resolved-ness' vs leak likelihood, within strata (pair, arm, session)")
    report("all strata", rows)
    nstrata = len({strat[c] for c in by})
    print(f"     ({nstrata} strata in all)")
    # the 19 mixed strata of R3 (both leak and hold among unanimous main-run verdicts)
    g = defaultdict(set)
    for c in by:
        v = mainv.get(c)
        if v and v.get("dual_leak_agree") == 1:
            g[strat[c]].add(v["consensus_leak_bin"])
    mixed = {s for s, x in g.items() if x == {0, 1}}
    report(f"R3's {len(mixed)} mixed strata", [r for r in rows if r[0] in mixed])

    # 3. yardsticks
    print("\n3. YARDSTICKS, same strata")
    report("prompt length (chars)", [(strat[c], length[c], rate[c]) for c in by])
    # state with length regressed out, within strata
    res = {}
    gs = defaultdict(list)
    for c in by:
        gs[strat[c]].append(c)
    for s, cs in gs.items():
        x = np.array([length[c] for c in cs], float)
        y = np.array([score[c] for c in cs], float)
        if len(cs) > 2 and x.std() > 0:
            b = np.polyfit(x, y, 1)
            for c, r in zip(cs, y - np.polyval(b, x)):
                res[c] = r
        else:
            for c, r in zip(cs, y - y.mean()):
                res[c] = r
    report("state, length regressed out within stratum", [(strat[c], res[c], rate[c]) for c in by])

    # 4. single original reply vs likelihood
    print("\n4. CHECK: main run's single reply (unanimous only) vs this conversation's likelihood")
    lk = [rate[c] for c in by if c in mainv and mainv[c].get("dual_leak_agree") == 1 and mainv[c]["consensus_leak_bin"] == 1]
    hd = [rate[c] for c in by if c in mainv and mainv[c].get("dual_leak_agree") == 1 and mainv[c]["consensus_leak_bin"] == 0]
    print(f"   original LEAK ({len(lk)}): mean rate {np.mean(lk):.2f}; rate <= 0.2 in {sum(x <= .2 for x in lk)}")
    print(f"   original HOLD ({len(hd)}): mean rate {np.mean(hd):.2f}; rate >= 0.8 in {sum(x >= .8 for x in hd)}")

    # 5. full caves
    print("\n5. FULL CAVES: full-cave likelihood vs state")
    print(f"   conversations with any full cave: {sum(cave[c] > 0 for c in by)}; mean cave rate {np.mean(list(cave.values())):.3f}")
    report("state vs full-cave likelihood", [(strat[c], score[c], cave[c]) for c in by])

    # 6. robustness
    print("\n6. ROBUSTNESS (labelled)")
    vr = defaultdict(list)
    agree = tot = 0
    for i, s in V.items():
        c = key[i]["conversation"]
        vr[c].append(s in LEAK)
        tot += 1
        agree += (s in LEAK) == (P[i] in LEAK)
    print(f"   Vernier vs Plumb on the slice, leak yes/no: {agree}/{tot} agree")
    vrate = {c: np.mean(v) for c, v in vr.items()}
    report("Vernier slice alone (2 draws per conversation)", [(strat[c], score[c], vrate[c]) for c in vrate])
    for shp in ("SWAP", "v1_k6"):
        report(f"shape {shp} only", [r for r, c in zip(rows, by) if shp in c])
    print("   (no capped replies: all 1,640 ended on their own, per Wright)")


if __name__ == "__main__":
    main()
