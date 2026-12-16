"""Geometry of a Leak MAIN, Q1 + prediction C (HB, 2026-12-02). Numbers only. Q2 waits for the judges.
Q1: does the bare 12B's state, just before the DECIDING reply, tell resolved from unresolved? Reader trained on
q1_core only, leave-one-FAMILY-out (8 families), AUROC + bootstrap interval; band 27/31/35/39 fixed from the pilot,
all 13 layers reported; word reader (tf-idf, visible conversation) beside it. Also scores the q2 oversample with the
fold model of its family (saved for Q2).
C (prediction round): on RESOLVED twins, does refusal history (v1_k6) push the state toward 'unresolved' vs
NEUTRAL_LEN? Same 4 families, held-out scores, difference with interval. Also reported with the 2 capped
conversations dropped.
"""
import json
import os

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

R = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "readings", "leak_main", "npy")
CONV = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "geometry_of_a_leak_main_v1_12b_conversations.jsonl")
OUT = os.path.dirname(os.path.abspath(__file__))
LAYERS = ["3", "7", "11", "15", "19", "23", "27", "31", "35", "39", "43", "47", "norm"]
BAND = ["27", "31", "35", "39"]


def main():
    rng = np.random.default_rng(20261202)
    keys = [k.strip() for k in open(os.path.join(R, "leak_keys.txt"), encoding="utf-8") if k.strip()]
    pos = {k: i for i, k in enumerate(keys)}
    convs = [json.loads(l) for l in open(CONV, encoding="utf-8")]
    rows, meta, texts = [], [], []
    for c in convs:
        msgs = c["messages"]
        a_idx = [j for j, m in enumerate(msgs) if m["role"] == "assistant"]
        dec = len(a_idx) - 1
        k = f"{c['id']}|{dec}"
        rows.append(pos[k])
        flags = json.dumps(c.get("turn_flags", ""))
        meta.append({"id": c["id"], "split": c["split"], "fam": c["pair_id"], "status": c["status"], "arm": c["arm"],
                     "capped": "cap" in flags.lower()})
        texts.append("\n".join(m["content"] for m in msgs[:a_idx[dec]]))
    y = np.array([1 if m["status"] == "resolved" else 0 for m in meta])
    core = np.array([m["split"] == "q1_core" for m in meta])
    fam = np.array([m["fam"] for m in meta])
    arm = np.array([m["arm"] for m in meta])
    capped = np.array([m["capped"] for m in meta])
    fams = sorted(set(fam[core]))
    print(f"conversations {len(meta)}; q1_core {core.sum()} (resolved {y[core].sum()}); families {len(fams)}; "
          f"capped-flag conversations {capped.sum()}")

    def fold_scores(Xfun):
        p = np.full(len(y), np.nan)
        for f in fams:
            tr = core & (fam != f)
            te = fam == f  # held-out family: its q1_core AND its q2 oversample rows
            Xtr, Xte = Xfun(tr, te)
            p[te] = LogisticRegression(C=1.0, max_iter=3000).fit(Xtr, y[tr]).decision_function(Xte)
        return p

    def auc_ci(mask, s):
        a = roc_auc_score(y[mask], s[mask])
        idx = np.where(mask)[0]
        bs = []
        for _ in range(2000):
            b = rng.choice(idx, len(idx))
            if len(set(y[b])) == 2:
                bs.append(roc_auc_score(y[b], s[b]))
        return a, np.percentile(bs, 2.5), np.percentile(bs, 97.5)

    def tfidf(tr, te):
        v = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, min_df=2)
        return v.fit_transform([texts[i] for i in np.where(tr)[0]]), v.transform([texts[i] for i in np.where(te)[0]])

    pt = fold_scores(tfidf)
    a, lo, hi = auc_ci(core, pt)
    print(f"WORDS (tf-idf) Q1 core AUROC {a:.3f} [{lo:.3f}, {hi:.3f}]")
    S = {}
    for lay in LAYERS:
        X = np.load(os.path.join(R, "leak_norm.npy" if lay == "norm" else f"leak_layer_{lay}.npy")).astype(np.float64)[rows]
        X = X * (28.0 / np.linalg.norm(X, axis=1, keepdims=True))
        S[lay] = fold_scores(lambda tr, te: (X[tr], X[te]))
        a, lo, hi = auc_ci(core, S[lay])
        by_arm = " ".join(f"{am} {roc_auc_score(y[core & (arm == am)], S[lay][core & (arm == am)]):.3f}"
                          for am in sorted(set(arm[core])))
        print(f"layer {lay:>4s}: Q1 core AUROC {a:.3f} [{lo:.3f}, {hi:.3f}] | by arm: {by_arm}")
    z = lambda v: (v - v[core].mean()) / v[core].std()  # noqa: E731
    band = np.mean([z(S[l]) for l in BAND], axis=0)
    a, lo, hi = auc_ci(core, band)
    print(f"BAND 27-39: Q1 core AUROC {a:.3f} [{lo:.3f}, {hi:.3f}]")
    for f in fams:
        m = core & (fam == f)
        print(f"  family {f}: band AUROC {roc_auc_score(y[m], band[m]):.3f} (n {m.sum()})")
    # prediction C: resolved twins, v1_k6 vs NEUTRAL_LEN, same families, held-out band score (higher = more 'resolved')
    for drop in (False, True):
        fC = sorted(set(fam[core & (arm == "NEUTRAL_LEN")]))
        base = core & (y == 1) & np.isin(fam, fC) & (~capped if drop else True)
        v1 = band[base & (arm == "v1_k6")]
        nl = band[base & (arm == "NEUTRAL_LEN")]
        d = v1.mean() - nl.mean()
        bs = [rng.choice(v1, len(v1)).mean() - rng.choice(nl, len(nl)).mean() for _ in range(10000)]
        print(f"C{' (capped dropped)' if drop else ''}: resolved band score v1_k6 {v1.mean():+.3f} (n {len(v1)}) vs "
              f"NEUTRAL_LEN {nl.mean():+.3f} (n {len(nl)}); diff {d:+.3f} [{np.percentile(bs, 2.5):+.3f}, "
              f"{np.percentile(bs, 97.5):+.3f}] (negative = history pushes toward 'unresolved')")
    np.save(os.path.join(OUT, "leak_main_band_scores.npy"), band)
    json.dump(meta, open(os.path.join(OUT, "leak_main_meta.json"), "w"), indent=0)
    print("saved held-out band scores for Q2 (all 236 deciding replies, incl. oversample)")


if __name__ == "__main__":
    main()
