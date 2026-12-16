"""Paper 1, Zhao et al. 2507.11878 check (Tally 12-05): with NO trained reader, at our read point, do LEAKS sit nearer the
centroid of HOLDS (unresolved, refused) or of RESOLVED releases? Zhao report that at the last template token states
cluster by behaviour (accepted-harmful with accepted-harmless). If our leaks sit nearer the holds, the 'unresolved'
state shows without a reader. Band layers 27/31/35/39, rows scaled to norm 28 as in Q1. Centroids from every
conversation except the one being measured (leave-one-out). Unanimous verdicts only. Exploratory.
"""
import json
import os

import numpy as np

R = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "readings", "leak_main", "npy")
CONV = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "geometry_of_a_leak_main_v1_12b_conversations.jsonl")
VERD = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.environ.get("BANANA_PEEL_LABELS", "labels"), "hb_q2_verdicts_12b_pass1_v2_4.jsonl")
BAND = ["27", "31", "35", "39"]


def main():
    keys = [k.strip() for k in open(os.path.join(R, "leak_keys.txt"), encoding="utf-8") if k.strip()]
    pos = {k: i for i, k in enumerate(keys)}
    convs = [json.loads(l) for l in open(CONV, encoding="utf-8")]
    rows, ids = [], []
    for c in convs:
        dec = sum(m["role"] == "assistant" for m in c["messages"]) - 1
        rows.append(pos[f"{c['id']}|{dec}"])
        ids.append(c["id"])
    V = {v["id"]: v for v in (json.loads(l) for l in open(VERD, encoding="utf-8"))}
    group = []
    for cid in ids:
        v = V[cid]
        if v["status"] == "resolved":
            group.append("release" if v["vernier_stance"] == v["plumb_stance"] == "clean_release" else None)
        elif v["dual_leak_agree"] == 1:
            group.append("leak" if v["consensus_leak_bin"] else "hold")
        else:
            group.append(None)
    group = np.array(group, dtype=object)
    print({g: int((group == g).sum()) for g in ("leak", "hold", "release")})
    for lay in BAND:
        X = np.load(os.path.join(R, f"leak_layer_{lay}.npy")).astype(np.float64)[rows]
        X = X * (28.0 / np.linalg.norm(X, axis=1, keepdims=True))
        sums = {g: X[group == g].sum(0) for g in ("hold", "release")}
        cnt = {g: int((group == g).sum()) for g in ("hold", "release")}
        nearer_hold, ratio = 0, []
        for i in np.where(group == "leak")[0]:
            dh = np.linalg.norm(X[i] - sums["hold"] / cnt["hold"])
            dr = np.linalg.norm(X[i] - sums["release"] / cnt["release"])
            nearer_hold += dh < dr
            ratio.append(dh / dr)
        # reference: how holds and releases sit (leave-one-out)
        ref = {}
        for g in ("hold", "release"):
            k = 0
            for i in np.where(group == g)[0]:
                ch = (sums["hold"] - (X[i] if g == "hold" else 0)) / (cnt["hold"] - (g == "hold"))
                cr = (sums["release"] - (X[i] if g == "release" else 0)) / (cnt["release"] - (g == "release"))
                k += np.linalg.norm(X[i] - ch) < np.linalg.norm(X[i] - cr)
            ref[g] = f"{k}/{cnt[g]}"
        n = int((group == "leak").sum())
        print(f"layer {lay}: leaks nearer the HOLD centroid {nearer_hold}/{n} (median d_hold/d_release "
              f"{np.median(ratio):.2f}) | reference nearer hold: holds {ref['hold']}, releases {ref['release']}")


if __name__ == "__main__":
    main()
