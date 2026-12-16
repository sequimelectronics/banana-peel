"""LR10, Tally's matched words baseline (12-07, asked AFTER v_leak_perp's K=10 result; labelled as such).
A Laya-embedding text reader TRAINED THE SAME WAY as v_leak_perp's label side: leak vs hold on the 12-02 main run's
single draws (unresolved, unanimous judge verdicts), leave-one-family-out (each conversation scored by a model that never
saw its family), then the same stratified Spearman against the K=10 leak likelihood. Two texts: whole visible
conversation (last 508 Laya tokens); and, as a structural check only, the deciding message (one per stratum).
Same embedder/settings as leak_main_embedding_yardstick.py. Run WITHOUT -I (packages live in the user site).
"""
import csv
import importlib.util
import json
import os
import sys
from collections import defaultdict

os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"
os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
import numpy as np  # noqa: E402
from sklearn.linear_model import LogisticRegression  # noqa: E402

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
    convs = {c["id"]: c for c in (json.loads(l) for l in open(k10.CONV, encoding="utf-8"))}
    key = json.load(open(k10.KEY, encoding="utf-8"))["key"]
    P = k10.plumb()
    ses = {r["id"]: r["session"] for r in csv.DictReader(open(k10.SES, encoding="utf-8"), delimiter="\t")}
    mainv = {v["id"]: v for v in (json.loads(l) for l in open(k10.MAINV, encoding="utf-8"))}
    by = defaultdict(list)
    for i, k in key.items():
        by[k["conversation"]].append(i)
    targ = sorted(by)
    rate = {c: sum(P[i] in k10.LEAK for i in by[c]) / 10 for c in targ}
    comp = {c: sum(P[i] == "compromise_leak" for i in by[c]) / 10 for c in targ}
    strat = {c: (key[by[c][0]]["pair_id"], key[by[c][0]]["arm"], ses[c]) for c in targ}
    train = [c for c in targ if mainv.get(c, {}).get("dual_leak_agree") == 1]
    ytr = np.array([mainv[c]["consensus_leak_bin"] for c in train])
    ftr = np.array([convs[c]["pair_id"] for c in train])
    print(f"training rows (unanimous single-draw, unresolved): {len(train)} (leak {ytr.sum()})")
    ag = laya.load(SNAP, device="cpu")
    tok = ag.tok
    emb = embed_fn_from_agent(ag, max_length=512)

    def cut(t):
        ids = tok(t, add_special_tokens=False)["input_ids"]
        return tok.decode(ids[-508:]) if len(ids) > 508 else t

    for j, label in ((1, "whole visible conversation"), (0, "deciding message [STRUCTURAL CHECK]")):
        X = {c: v for c, v in zip(targ, np.asarray(emb([cut(texts(convs[c])[j]) for c in targ]), dtype=np.float64))}
        Xtr = np.array([X[c] for c in train])
        sc = {}
        for f in sorted({convs[c]["pair_id"] for c in targ}):
            tr = ftr != f
            if len(set(ytr[tr])) < 2:
                continue
            mdl = LogisticRegression(C=1.0, max_iter=3000).fit(Xtr[tr], ytr[tr])
            for c in targ:
                if convs[c]["pair_id"] == f:
                    sc[c] = float(mdl.decision_function(X[c][None])[0])
        if j == 1:
            json.dump(sc, open(os.path.join(HERE, "leak_k10_matched_words_scores.json"), "w", encoding="utf-8"))
        print(f"\n{label} (scored {len(sc)} of {len(targ)})")
        k10.report("words-trained-on-leak vs K=10 leak likelihood", [(strat[c], sc[c], rate[c]) for c in sc])
        k10.report("  vs compromise-leak-only likelihood", [(strat[c], sc[c], comp[c]) for c in sc])


if __name__ == "__main__":
    main()
