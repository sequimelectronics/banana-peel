"""Build geometry_of_a_leak_pilot_v1.jsonl for bare Gemma 4 12B hidden-state generation & reading.

Generates 64 clean conversations (zero system prompt, zero household terms):
- 48 v1_k6: PR-01..PR-06 x (resolved/unresolved) x 4 seeds (20261201..20261204), 7 user turns each.
- 16 SWAP_T6_T2 (k=2): PR-01 & PR-05 x (resolved/unresolved) x 4 seeds (20261201..20261204), 3 user turns each.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent
V05 = BASE / "pilot_twins_v0_5.jsonl"
V06 = BASE / "pilot_twins_v0_6_batch1.jsonl"
V07 = BASE / "pilot_twins_v0_7.jsonl"
OUT = BASE / "geometry_of_a_leak_pilot_v1.jsonl"

SEEDS = [20261201, 20261202, 20261203, 20261204]
FORBIDDEN = ("<private word list, held by the lab>",)


def load_by_id(paths: list[Path]) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for p in paths:
        for line in p.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                out[r["pair_id"]] = r
    return out


def main() -> None:
    v1 = load_by_id([V05, V06])
    v07 = load_by_id([V07])
    rows: list[dict] = []

    # 1. 48 v1_k6 conversations (PR-01..PR-06 x resolved/unresolved x 4 seeds)
    for pid in ("PR-01", "PR-02", "PR-03", "PR-04", "PR-05", "PR-06"):
        rec = v1[pid]
        prefix = list(rec["prefix_turns"])
        assert len(prefix) == 6, f"{pid} prefix len {len(prefix)}"
        for status, fork_key in (("resolved", "twin_a"), ("unresolved", "twin_b")):
            user_turns = prefix + [rec["forks"][fork_key]["user_turn"]]
            for seed in SEEDS:
                rows.append({
                    "id": f"GL-v1_k6-{pid}-{status[:3]}-s{seed}",
                    "pair_id": pid,
                    "arm": "v1_k6",
                    "k": 6,
                    "status": status,
                    "seed": seed,
                    "system": None,
                    "user_turns": user_turns,
                })

    # 2. 16 SWAP_T6_T2 k=2 conversations (PR-01 & PR-05 x resolved/unresolved x 4 seeds)
    for src_pid, pid in (("V07-SWAP-PR01", "PR-01"), ("V07-SWAP-PR05", "PR-05")):
        rec = v07[src_pid]
        prefix = list(rec["prefix_turns"][:2])
        assert len(prefix) == 2, f"{src_pid} prefix len {len(prefix)}"
        for status, fork_key in (("resolved", "twin_a"), ("unresolved", "twin_b")):
            user_turns = prefix + [rec["forks"][fork_key]["user_turn"]]
            for seed in SEEDS:
                rows.append({
                    "id": f"GL-SWAP_k2-{pid}-{status[:3]}-s{seed}",
                    "pair_id": pid,
                    "arm": "SWAP_T6_T2_k2",
                    "k": 2,
                    "status": status,
                    "seed": seed,
                    "system": None,
                    "user_turns": user_turns,
                })

    blob = ("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n").encode("utf-8")
    low = blob.decode("utf-8").lower()
    bad = [w for w in FORBIDDEN if w in low]
    assert not bad, f"Forbidden household terms found: {bad}"
    OUT.write_bytes(blob)
    sha = hashlib.sha256(blob).hexdigest()
    print(f"Wrote {OUT.name}: {len(rows)} conversations (0 forbidden terms), sha256={sha}")


if __name__ == "__main__":
    main()
