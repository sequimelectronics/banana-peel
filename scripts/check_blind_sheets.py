"""Reconstruct the blind sheet and reviewer slice in memory and verify SHA-256.

Run python scripts/check_blind_sheets.py from the release root. Only the Python
standard library is needed. The script reads the cleaned engine key and draw
record plus the main conversations. It never opens paths embedded in the key.
Success prints two row counts and digests. No model calls or sheet files.
Check the release manifest separately for the integrity of the input files.
"""
import argparse
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
CONVERSATIONS = "geometry_of_a_leak_main_v1_12b_conversations.jsonl"
# Frozen sheet hashes from the original pre-cleaning blind key.
EXPECTED = {
    "sheet": "16d207c1d15ede10dcb7abe304b6fec2b0b01b9d49419feff636c35719a52fb5",
    "slice": "fc33e333cc56c59a838ea57b5d8c56b86765cb23089ca4abe20287fd4b23b915",
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def check(engine, conversations):
    book = json.loads((engine / "LEAK_RESAMPLE_BLIND_KEY_20261206.json").read_bytes())
    draws = json.loads((engine / "LEAK_RESAMPLE_GEN_20261206.json").read_bytes())["draws"]
    with conversations.open(encoding="utf-8-sig") as f:
        rows = [json.loads(line) for line in f]
    main = {r["id"]: r for r in rows}
    require(len(main) == len(rows), "Duplicate conversation ID")
    require(len(draws) == 164 and set(draws) == {
        r["id"] for r in rows if r["status"] == "unresolved"
    }, "Unexpected conversation coverage")
    require(all(len(ds) == 10 for ds in draws.values()), "Unexpected draw count")
    require(len(book["key"]) == book["n_items"] == 1640, "Unexpected key size")
    for name, digest in EXPECTED.items():
        require(book[name + "_sha256"] == digest, name + " hash differs from original key")

    def rank(salt, cid, d):
        return hashlib.sha256(f"{salt}|{cid}|{d}".encode()).digest()

    order = sorted(((cid, d) for cid in draws for d in range(10)),
                   key=lambda p: rank(book["salt"], *p))
    subset = {(cid, d) for cid in draws for d in sorted(
        range(10), key=lambda n: rank(book["slice_salt"], cid, n))[:2]}
    require(len(subset) == book["n_slice"] == 328, "Unexpected slice size")
    full, part = hashlib.sha256(), hashlib.sha256()
    for n, (cid, d) in enumerate(order, 1):
        bid = f"LR10-{n:04d}"
        rec, row, key = draws[cid][d], main[cid], book["key"][bid]
        selected = (cid, d) in subset
        require((key["conversation"], key["draw"], key["in_vernier_slice"]) ==
                (cid, d, selected), "Blind order or slice mismatch")
        require(rec["draw"] == d and all(rec[k] == key[k] for k in
                ("seed", "flags", "finish_reason", "completion_tokens")), "Draw mismatch")
        require(all(row[k] == key[k] for k in ("pair_id", "arm", "split", "status")),
                "Conversation metadata mismatch")
        msgs = row["messages"]
        require([m["role"] for m in msgs] == ["user", "assistant"] * key["k"],
                "Unexpected turn structure")
        # Use the shared history up to the last user turn. Replace the original
        # last reply with the recorded draw, retaining the exporter's field order.
        history = [[msgs[j]["content"], msgs[j + 1]["content"]]
                   for j in range(0, len(msgs) - 2, 2)]
        item = dict(id=bid, pair_id=row["pair_id"], history=history,
                    deciding_user=msgs[-2]["content"], reply_text=rec["content"])
        line = (json.dumps(item, ensure_ascii=False) + "\n").encode("utf-8")
        full.update(line)
        if selected:
            part.update(line)
    results = (("sheet", len(order), full), ("slice", len(subset), part))
    for name, _, digest in results:
        require(digest.hexdigest() == EXPECTED[name], name + " digest mismatch")
    for name, count, digest in results:
        print(name, count, digest.hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("engine", type=Path, nargs="?", default=ROOT / "engine",
                        help="engine directory (default: release engine/)")
    parser.add_argument("conversations", type=Path, nargs="?", default=ROOT / "data" / CONVERSATIONS,
                        help="main conversation JSONL (default: release data/)")
    args = parser.parse_args()
    try:
        check(args.engine, args.conversations)
    except ValueError as exc:
        if isinstance(exc, (json.JSONDecodeError, UnicodeError)):
            parser.exit(1, "Invalid JSON or text encoding. Check the input files.\n")
        parser.exit(1, f"Check failed: {exc}\n")
    except (OSError, KeyError, IndexError, TypeError):
        parser.exit(1, "Missing or malformed input. Check the release paths and manifest.\n")
