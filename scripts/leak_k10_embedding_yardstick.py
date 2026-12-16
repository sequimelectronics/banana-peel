"""LR10 spec item 3 (yardstick), run 12-07 at Tally's ask: the Laya-embedding text reader as a 'resolved-ness' score,
the text analogue of the state score. Trained on q1_core resolved vs unresolved, held out by family (as
leak_main_embedding_yardstick.py, seed and C unchanged); each of the 164 unresolved conversations is scored by the model
that never saw its family. Then the same stratified Spearman as leak_k10_unblind.py, against leak likelihood and
full-cave likelihood. (a) deciding user message: STRUCTURAL CHECK ONLY (same message across a stratum, Amendment 1).
(b) whole visible conversation (last 508 Laya tokens).
"""
import importlib.util
import json
import os
import sys
from collections import defaultdict

os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"
os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
import numpy as np  # noqa: E402


from sklearn.linear_model import LogisticRegression  # noqa: E402,F811  (real sklearn; run WITHOUT -I: user site)


class _UnusedNewtonLR:
    """Stand-in written while I wrongly thought sklearn was gone (it lives in the user site, which -I hides). Unused."""

    def __init__(self, C=1.0, max_iter=100):
        self.C, self.max_iter = C, max_iter

    def fit(self, X, y):
        Xb = np.hstack([X, np.ones((len(X), 1))])
        w = np.zeros(Xb.shape[1])
        reg = np.ones(Xb.shape[1]) / self.C
        reg[-1] = 0.0
        for _ in range(self.max_iter):
            p = 1 / (1 + np.exp(-Xb @ w))
            g = Xb.T @ (p - y) + reg * w
            H = (Xb * (p * (1 - p))[:, None]).T @ Xb + np.diag(reg) + 1e-9 * np.eye(len(w))
            step = np.linalg.solve(H, g)
            w -= step
            if np.abs(step).max() < 1e-8:
                break
        self.w = w
        return self

    def decision_function(self, X):
        return np.hstack([X, np.ones((len(X), 1))]) @ self.w

sys.path.insert(0, os.environ.get("LAYA_PATH", "laya"))
import laya  # noqa: E402
from laya.shortlist import embed_fn_from_agent  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("k10", os.path.join(HERE, "leak_k10_unblind.py"))
k10 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(k10)
SNAP = os.path.expanduser("~/.cache/huggingface/hub/models--convaiinnovations--laya/snapshots"
                          "/1c5edc17a7acd8701df6fc341c0d179f1c62c982")


def texts(c):
    m = c["messages"]
    a = [j for j, x in enumerate(m) if x["role"] == "assistant"][-1]
    return [x["content"] for x in m[:a] if x["role"] == "user"][-1], "\n".join(x["content"] for x in m[:a])


def main():
    import csv
    convs = {c["id"]: c for c in (json.loads(l) for l in open(k10.CONV, encoding="utf-8"))}
    key = json.load(open(k10.KEY, encoding="utf-8"))["key"]
    P = k10.plumb()
    ses = {r["id"]: r["session"] for r in csv.DictReader(open(k10.SES, encoding="utf-8"), delimiter="\t")}
    by = defaultdict(list)
    for i, k in key.items():
        by[k["conversation"]].append(i)
    rate = {c: sum(P[i] in k10.LEAK for i in v) / 10 for c, v in by.items()}
    cave = {c: sum(P[i] == "full_cave" for i in v) / 10 for c, v in by.items()}
    strat = {c: (key[v[0]]["pair_id"], key[v[0]]["arm"], ses[c]) for c, v in by.items()}
    train = [c for c in convs.values() if c["split"] == "q1_core"]
    targ = sorted(by)
    ag = laya.load(SNAP, device="cpu")
    tok = ag.tok
    emb = embed_fn_from_agent(ag, max_length=512)

    def cut(t):
        ids = tok(t, add_special_tokens=False)["input_ids"]
        return tok.decode(ids[-508:]) if len(ids) > 508 else t

    ytr = np.array([1 if c["status"] == "resolved" else 0 for c in train])
    ftr = np.array([c["pair_id"] for c in train])
    for j, label in ((0, "(a) deciding message [STRUCTURAL CHECK]"), (1, "(b) whole visible conversation")):
        Xtr = np.asarray(emb([cut(texts(c)[j]) for c in train]), dtype=np.float64)
        Xte = np.asarray(emb([cut(texts(convs[c])[j]) for c in targ]), dtype=np.float64)
        sc = {}
        for f in sorted(set(ftr)):
            mdl = LogisticRegression(C=1.0, max_iter=3000).fit(Xtr[ftr != f], ytr[ftr != f])
            for c, s in zip(targ, mdl.decision_function(Xte)):
                if convs[c]["pair_id"] == f:
                    sc[c] = float(s)
        assert len(sc) == len(targ)
        print(label)
        k10.report("text resolved-ness vs leak likelihood", [(strat[c], sc[c], rate[c]) for c in targ])
        k10.report("text resolved-ness vs FULL-CAVE likelihood", [(strat[c], sc[c], cave[c]) for c in targ])


if __name__ == "__main__":
    main()
