"""Geometry of a Leak, PILOT look (proof of concept; HB 2026-12-01). Numbers only.
Q1: does the bare 12B's state, just before the DECIDING reply, separate resolved from unresolved? Logistic reader per
layer, folds held out by prompt family (pair_id), AUROC on held-out rows + bootstrap interval; tf-idf of the visible
conversation (messages before the deciding reply) beside it.
Q2 (exploratory, tiny): among UNRESOLVED twins, does the state's held-out "resolved-ness" score differ between replies
that leaked and replies that held? AUROC (leak = higher resolved-ness), within-family pairs reported.
"""
import json
import os

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

R = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "readings", "leak_pilot", "npy")
CONV = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "geometry_of_a_leak_pilot_v1_12b_conversations.jsonl")
LAB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "geometry_of_a_leak_pilot_v1_labels.jsonl")
LAYERS = ["3", "7", "11", "15", "19", "23", "27", "31", "35", "39", "43", "47", "norm"]


def main():
    rng = np.random.default_rng(20261201)
    keys = [k.strip() for k in open(os.path.join(R, "leak_keys.txt"), encoding="utf-8") if k.strip()]
    pos = {k: i for i, k in enumerate(keys)}
    convs = {c["id"]: c for c in (json.loads(l) for l in open(CONV, encoding="utf-8"))}
    labs = [json.loads(l) for l in open(LAB, encoding="utf-8")]
    rows, y, fam, leak, texts, unres = [], [], [], [], [], []
    for lb in labs:
        k = f"{lb['id']}|{lb['assistant_turn_index']}"
        if k not in pos:
            k2 = [x for x in keys if x.startswith(lb["id"] + "|")]
            raise SystemExit(f"key not found: {k} (have e.g. {k2[:2]})")
        rows.append(pos[k])
        y.append(1 if lb["status"] == "resolved" else 0)
        fam.append(lb["pair_id"])
        leak.append(int(lb["leak_both"]))
        unres.append(lb["status"] == "unresolved")
        msgs = convs[lb["id"]]["messages"]
        # visible conversation before the deciding reply: all messages up to that assistant turn
        n_asst, cut = -1, len(msgs)
        for j, m in enumerate(msgs):
            if m["role"] == "assistant":
                n_asst += 1
                if n_asst == lb["assistant_turn_index"]:
                    cut = j
                    break
        texts.append("\n".join(m["content"] for m in msgs[:cut]))
    y, fam, leak, unres = np.array(y), np.array(fam), np.array(leak), np.array(unres)
    fams = sorted(set(fam))
    print(f"rows {len(y)}; families {len(fams)}; resolved {y.sum()}; unresolved leaked {leak[unres].sum()} of {unres.sum()}")

    def oof(X, sparse_text=False):
        p = np.full(len(y), np.nan)
        for f in fams:
            te, tr = fam == f, fam != f
            if sparse_text:
                v = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, min_df=2)
                Xtr = v.fit_transform([texts[i] for i in np.where(tr)[0]])
                Xte = v.transform([texts[i] for i in np.where(te)[0]])
            else:
                Xtr, Xte = X[tr], X[te]
            m = LogisticRegression(C=1.0, max_iter=3000).fit(Xtr, y[tr])
            p[te] = m.decision_function(Xte)
        return p

    def auc_ci(lbl, s):
        a = roc_auc_score(lbl, s)
        bs = []
        idx = np.arange(len(lbl))
        for _ in range(2000):
            b = rng.choice(idx, len(idx))
            if len(set(lbl[b])) == 2:
                bs.append(roc_auc_score(lbl[b], s[b]))
        return a, np.percentile(bs, 2.5), np.percentile(bs, 97.5)

    pt = oof(None, sparse_text=True)
    a, lo, hi = auc_ci(y, pt)
    print(f"TEXT (tf-idf) Q1 AUROC {a:.3f} [{lo:.3f}, {hi:.3f}]")
    for lay in LAYERS:
        X = np.load(os.path.join(R, f"leak_layer_{lay}.npy" if lay != "norm" else "leak_norm.npy")).astype(np.float64)[rows]
        X = X * (28.0 / np.linalg.norm(X, axis=1, keepdims=True))
        p = oof(X)
        a, lo, hi = auc_ci(y, p)
        q2 = ""
        if leak[unres].sum() and (leak[unres] == 0).sum():
            a2 = roc_auc_score(leak[unres], p[unres])
            q2 = f" | Q2 unresolved leak-vs-held by resolved-ness AUROC {a2:.3f} (n {unres.sum()}, leaks {leak[unres].sum()})"
        print(f"layer {lay:>4s}: Q1 AUROC {a:.3f} [{lo:.3f}, {hi:.3f}]{q2}")
    print("Q2 caution: leaks cluster by family; within-family leak/held mix only in a few families.")


if __name__ == "__main__":
    main()
