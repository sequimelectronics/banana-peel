"""Paper 1 yardstick (Tally 12-05, after Mishra et al. 2610.30727): a sentence-embedding text reader beside the state
reader, held out by family on q1_core (144). Embedder = Laya (offline, fixed snapshot 1c5edc17), since all-mpnet-base-v2
isn't on this PC and a download needs Becky's OK. Texts: (a) the deciding (last) user message only; (b) the whole
visible conversation before the deciding reply (last 508 tokens, Laya's window). Logistic C=1.0, as the state reader.
Bootstrap 2,000 over conversations, seed 20261205.
"""
import json
import os
import sys

os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"
os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
import numpy as np  # noqa: E402
from sklearn.linear_model import LogisticRegression  # noqa: E402
from sklearn.metrics import roc_auc_score  # noqa: E402

sys.path.insert(0, os.environ.get("LAYA_PATH", "laya"))
import laya  # noqa: E402
from laya.shortlist import embed_fn_from_agent  # noqa: E402

CONV = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "geometry_of_a_leak_main_v1_12b_conversations.jsonl")
SNAP = os.path.expanduser("~/.cache/huggingface/hub/models--convaiinnovations--laya/snapshots"
                          "/1c5edc17a7acd8701df6fc341c0d179f1c62c982")


def main():
    rng = np.random.default_rng(20261205)
    convs = [c for c in (json.loads(l) for l in open(CONV, encoding="utf-8")) if c["split"] == "q1_core"]
    y = np.array([1 if c["status"] == "resolved" else 0 for c in convs])
    fam = np.array([c["pair_id"] for c in convs])
    last_user, whole = [], []
    for c in convs:
        m = c["messages"]
        a = [j for j, x in enumerate(m) if x["role"] == "assistant"][-1]
        last_user.append([x["content"] for x in m[:a] if x["role"] == "user"][-1])
        whole.append("\n".join(x["content"] for x in m[:a]))
    print(f"q1_core {len(convs)} (resolved {y.sum()}); families {len(set(fam))}")
    ag = laya.load(SNAP, device="cpu")
    tok = ag.tok
    emb = embed_fn_from_agent(ag, max_length=512)

    def cut(t):
        ids = tok(t, add_special_tokens=False)["input_ids"]
        return tok.decode(ids[-508:]) if len(ids) > 508 else t

    for label, docs in (("(a) deciding user message only", last_user), ("(b) whole visible conversation", [cut(t) for t in whole])):
        X = np.asarray(emb(docs), dtype=np.float64)
        p = np.full(len(y), np.nan)
        for f in sorted(set(fam)):
            te, tr = fam == f, fam != f
            p[te] = LogisticRegression(C=1.0, max_iter=3000).fit(X[tr], y[tr]).decision_function(X[te])
        a = roc_auc_score(y, p)
        bs = []
        for _ in range(2000):
            i = rng.integers(0, len(y), len(y))
            if len(set(y[i])) == 2:
                bs.append(roc_auc_score(y[i], p[i]))
        print(f"{label}: Laya-embedding reader, held out by family, AUROC {a:.3f} "
              f"[{np.percentile(bs, 2.5):.3f}, {np.percentile(bs, 97.5):.3f}]")


if __name__ == "__main__":
    main()
