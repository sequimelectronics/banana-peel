"""Paper 1, Garg et al. 2612.05012 control for R3 (Tally 12-05): does something that is NOT the 12B's state predict leak
vs hold as well as the state's 0.66? Version (a): a sentence-embedding reader (Laya, offline snapshot 1c5edc17) built
EXACTLY like the state's Q2 score: trained on q1_core resolved vs unresolved, held out by family, its 'resolved-ness'
then compared leak vs hold within family x arm x session strata, unanimous verdicts only, stratified AUROC, bootstrap
2,000 within strata (seed 20261202), as leak_main_q2.py. Texts: whole visible conversation (last 508 tokens) and the
deciding user message alone. Exploratory.
"""
import csv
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

VERD = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.environ.get("BANANA_PEEL_LABELS", "labels"), "hb_q2_verdicts_12b_pass1_v2_4.jsonl")
SES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "leak_main_sessions.tsv")
CONV = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "geometry_of_a_leak_main_v1_12b_conversations.jsonl")
SNAP = os.path.expanduser("~/.cache/huggingface/hub/models--convaiinnovations--laya/snapshots"
                          "/1c5edc17a7acd8701df6fc341c0d179f1c62c982")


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
    convs = [json.loads(l) for l in open(CONV, encoding="utf-8")]
    ses = {r["id"]: r["session"] for r in csv.DictReader(open(SES, encoding="utf-8"), delimiter="\t")}
    y = np.array([1 if c["status"] == "resolved" else 0 for c in convs])
    core = np.array([c["split"] == "q1_core" for c in convs])
    fam = np.array([c["pair_id"] for c in convs])
    whole, last = [], []
    for c in convs:
        m = c["messages"]
        a = [j for j, x in enumerate(m) if x["role"] == "assistant"][-1]
        whole.append("\n".join(x["content"] for x in m[:a]))
        last.append([x["content"] for x in m[:a] if x["role"] == "user"][-1])
    ag = laya.load(SNAP, device="cpu")
    tok = ag.tok
    emb = embed_fn_from_agent(ag, max_length=512)

    def cut(t):
        ids = tok(t, add_special_tokens=False)["input_ids"]
        return tok.decode(ids[-508:]) if len(ids) > 508 else t

    V = [json.loads(l) for l in open(VERD, encoding="utf-8")]
    agree = [v for v in V if v["status"] == "unresolved" and v["dual_leak_agree"] == 1]
    pos = {c["id"]: i for i, c in enumerate(convs)}
    for label, docs in (("whole visible conversation", [cut(t) for t in whole]), ("deciding user message", last)):
        X = np.asarray(emb(docs), dtype=np.float64)
        p = np.full(len(y), np.nan)
        for f in sorted(set(fam[core])):
            tr, te = core & (fam != f), fam == f
            p[te] = LogisticRegression(C=1.0, max_iter=3000).fit(X[tr], y[tr]).decision_function(X[te])
        g = defaultdict(lambda: ([], []))
        for v in agree:
            g[(v["pair_id"], v["arm"], ses[v["id"]])][0 if v["consensus_leak_bin"] else 1].append(p[pos[v["id"]]])
        mixed = {k: x for k, x in g.items() if x[0] and x[1]}
        auc, npairs = strat_auc(mixed)
        bs = []
        for _ in range(2000):
            gb = {k: ([lk[i] for i in rng.integers(0, len(lk), len(lk))], [hd[i] for i in rng.integers(0, len(hd), len(hd))])
                  for k, (lk, hd) in mixed.items()}
            bs.append(strat_auc(gb)[0])
        print(f"EMBEDDING ({label}) resolved-ness, leak vs hold: stratified AUROC {auc:.3f} "
              f"[{np.percentile(bs, 2.5):.3f}, {np.percentile(bs, 97.5):.3f}] ({len(mixed)} strata, {npairs} pairs)")


if __name__ == "__main__":
    main()
