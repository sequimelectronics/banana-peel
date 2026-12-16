"""Paper 1, R3 single-reply check. Run in scripts/ after leak_main_q1.py.

Uses Q1's held-out scores and metadata beside this file. Set BANANA_PEEL_LABELS
to labels (default) or labels_with8. The single-reply verdicts are identical
in both v2.4 exports. Only aggregate results are printed.
"""
import csv
import hashlib
import json
import os
from collections import defaultdict
from pathlib import Path

import numpy as np


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
VERDICT_SHA256 = "9deba3cfe461f3c1d69f8cb13d21b86475bac06358ae948a3f61f5f4b099bf2c"


def groups():
    variant = os.environ.get("BANANA_PEEL_LABELS", "labels")
    if variant not in ("labels", "labels_with8"):
        raise ValueError("BANANA_PEEL_LABELS must be labels or labels_with8")
    verdicts = (ROOT / variant / "hb_q2_verdicts_12b_pass1_v2_4.jsonl").read_bytes()
    if hashlib.sha256(verdicts).hexdigest() != VERDICT_SHA256:
        raise ValueError("Unexpected v2.4 verdict bytes. Check provenance and line endings.")
    meta = json.loads((HERE / "leak_main_meta.json").read_text(encoding="utf8"))
    scores = np.load(HERE / "leak_main_band_scores.npy", allow_pickle=False).reshape(-1)
    state = dict(zip((row["id"] for row in meta), scores, strict=True))
    if len(state) != len(meta) or not np.isfinite(scores).all():
        raise ValueError("Duplicate Q1 IDs or nonfinite scores")
    with (ROOT / "data/leak_main_sessions.tsv").open(encoding="utf8", newline="") as f:
        sessions = {row["id"]: row["session"] for row in csv.DictReader(f, delimiter="\t")}
    length = {}
    conversations = ROOT / "data/geometry_of_a_leak_main_v1_12b_conversations.jsonl"
    with conversations.open(encoding="utf8") as f:
        for line in f:
            row = json.loads(line)
            messages = row["messages"]
            last = max(i for i, m in enumerate(messages) if m["role"] == "assistant")
            length[row["id"]] = sum(len(m["content"]) for m in messages[:last])
    result = defaultdict(lambda: [[], []])
    for line in verdicts.splitlines():
        row = json.loads(line)
        if row["status"] != "unresolved" or not row["dual_leak_agree"]:
            continue
        cid = row["id"]
        key = row["pair_id"], row["arm"], sessions[cid]
        result[key][int(row["consensus_leak_bin"])].append((state[cid], length[cid]))
    return result


def win(x, y):
    return (x > y) + 0.5 * (x == y)


def main():
    rng = np.random.default_rng(41873)
    draws = 20_000
    parts, boot, den, keys = [], [], [], []
    for key, (hold, leak) in sorted(groups().items()):
        if not hold or not leak:
            continue
        x, y = np.array(leak), np.array(hold)
        den.append(len(x) * len(y))
        keys.append(key)
        parts.append(win(x[:, None, :], y[None, :, :]).sum((0, 1)))
        # Resample conversations within each class and stratum, using the same
        # indices for both measures. Do not resample individual comparisons.
        xi = rng.integers(len(x), size=(draws, len(x)))
        yi = rng.integers(len(y), size=(draws, len(y)))
        boot.append(win(x[xi][:, :, None, :], y[yi][:, None, :, :]).sum((1, 2)))
    if sum(den) != 182 or len(keys) != 11:
        raise ValueError("Expected 182 comparisons in 11 mixed strata")
    largest = np.argmax(den)
    print("largest cell", keys[largest], max(den))
    all_cells = np.arange(len(keys))
    for label, idx in [("all", all_cells), ("omit largest", np.delete(all_cells, largest))]:
        total = np.array(den)[idx].sum()
        point = np.stack(parts)[idx].sum(0) / total
        reps = np.stack(boot)[idx].sum(0) / total
        print(label, total, "state,length", point, "paired gap", point[0] - point[1],
              "gap percentile 95%", np.quantile(reps[:, 0] - reps[:, 1], [.025, .975]),
              "state 95%", np.quantile(reps[:, 0], [.025, .975]))
        if label == "all" and not np.allclose(point, [.753, .687], atol=.00051):
            raise ValueError("Unexpected state or prompt-length estimate")
    print("equal-cell means", np.mean(np.stack(parts) / np.array(den)[:, None], axis=0))


if __name__ == "__main__":
    main()
