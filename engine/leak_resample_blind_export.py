"""Blind sheets of the "ten draws per conversation" replies (HB's SPEC_LEAK_RESAMPLE_K10_20261206.md), for the two
blind judges, Plumb and Vernier (2026-12-06). Files only: no server is started and no request is sent. Modelled on
short_window_blind_export.py. Drafted through the API helper; every line read by Wright (12-06) before use.

THE STUDY: the 164 unresolved q1_core / q2_oversample conversations of the 12-02 main run each received K = 10 NEW
replies to their deciding prompt, made by leak_resample_run_20261206.py. That is 1,640 replies.
  - Plumb judges ALL 1,640 replies, blind.
  - Vernier judges 2 of the 10 draws of every conversation, 328 replies, blind. This is Amendment 1: a seeded choice
    made BEFORE judging, across conversations.

WHAT IS LOADED: leak_resample_run_20261206.py, which lies beside this file. It is loaded BY PATH, from exactly the bytes
whose sha256 equals RESAMPLE_SHA, using types.ModuleType + exec(compile(...)) with sys.argv saved and restored. Its mode
dispatch is guarded by __name__, so loading it runs no mode and sends nothing. It is called rr. While loading, rr itself
loads the approved main runner (rr.mr), pinned by that file's own sha256.
  From rr this script uses:
    - rr.conversations(): the 164 conversations with their main-run turns; the main state is read only
    - rr.load_own(ids): rr's state, read only
    - rr.seed_of, rr.K and rr.N_CONV
    - rr.mr.messages_before and rr.mr.ZONE
  Nothing that writes is ever called: not rr.check (it writes the id list), not rr.save_own and not rr.generate.

REQUIRED: every one of the 164 conversations has exactly K = 10 draws in rr's state. Each record's "draw" is its index
and its "seed" equals rr.seed_of(id, draw). Otherwise the script refuses and prints the counts (complete / incomplete).

WHAT A SHEET LINE HOLDS: {"id", "pair_id", "history", "deciding_user", "reply_text"}, one line per (conversation, draw).
  - messages = rr.mr.messages_before(row, main_turns, last), exactly the prompt the draws were made from. It must
    alternate user / assistant and end with the last user turn.
  - history is the earlier [user, assistant] pairs.
  - deciding_user is the last user turn.
  - reply_text is the draw's "content".
  - pair_id is the row's pair_id.
THE ORDER: by sha256(salt | conversation id | draw). The ids are LR10-0001.. in that order. The salt is os.urandom and is
written only into the key.
VERNIER'S SLICE: for each conversation, its 10 draws are sorted by sha256(slice_salt | conversation id | draw) and the
first two are taken. The slice_salt is a second os.urandom salt, written only into the key. The slice sheet holds exactly
those 328 lines, with the same ids and the same bytes per line as the full sheet, in the full sheet's order.
NOTHING of prompt or reply text is ever printed. Only ids, counts, flags and hashes are printed.
Writes: the two sheets next to HB's other lab files, then the key (holding both sheets' sha256) in the zone. None of the
three files is ever overwritten.
  python -I leak_resample_blind_export.py           writes the two sheets and the key
  python -I leak_resample_blind_export.py check     loads and checks; prints counts; writes nothing
"""
import hashlib, json, os, sys, types
from collections import Counter
from pathlib import Path

if not __debug__:
    raise SystemExit("REFUSED: run without -O: every check in this script is an assert")

HERE = Path(__file__).parent
RESAMPLE_NAME = "leak_resample_run_20261206.py"
RESAMPLE_SHA = "7b4461c3d020694ea51f23ff4e9d0e3ea7c60b01d36755af3d8cfdca7bc9319c"
SHEET_DIR = Path(r"<local>")
SHEET_NAME = "leak_resample_k10_blind_sheet_v1.jsonl"
SLICE_NAME = "leak_resample_k10_blind_sheet_v1_vernier_slice.jsonl"
KEYF_NAME = "LEAK_RESAMPLE_BLIND_KEY_20261206.json"
WANT_K = 10
WANT_N_CONV = 164
N_SLICE_PER_CONV = 2
LINE_FIELDS = {"id", "pair_id", "history", "deciding_user", "reply_text"}
KEY_FIELDS = ("conversation", "draw", "seed", "split", "arm", "k", "pair_id", "status", "flags", "finish_reason",
              "completion_tokens")


def load_resample():
    """The resample runner, checked BEFORE any of it runs, and loaded from exactly the bytes that were checked."""
    path = HERE / RESAMPLE_NAME
    raw = path.read_bytes()
    got = hashlib.sha256(raw).hexdigest()
    if got != RESAMPLE_SHA:
        raise SystemExit(f"REFUSED: {RESAMPLE_NAME} is not the pinned file (sha256 {got[:16]}...); nothing was run")
    mod = types.ModuleType("leak_resample_run_20261206")
    mod.__file__ = str(path)
    saved, sys.argv = sys.argv, [str(path)]
    try:
        exec(compile(raw, str(path), "exec"), mod.__dict__)   # its mode dispatch is guarded by __name__; nothing runs
    finally:
        sys.argv = saved
    assert all(callable(getattr(mod, n, None)) for n in ("conversations", "load_own", "seed_of")), \
        "REFUSED: the resample runner module is incomplete"
    assert mod.K == WANT_K and mod.N_CONV == WANT_N_CONV, \
        f"REFUSED: the resample runner says K={mod.K}, N_CONV={mod.N_CONV}; want {WANT_K}, {WANT_N_CONV}"
    assert callable(getattr(mod.mr, "messages_before", None)), "REFUSED: the main runner has no messages_before"
    assert isinstance(mod.mr.ZONE, Path), "REFUSED: the main runner exports no ZONE"
    return mod


def history_of(rr, row, main_turns):
    """(history, deciding_user) from exactly the messages the draws were made from."""
    cid = row["id"]
    n = len(row["user_turns"])
    assert n >= 1, f"REFUSED: {cid}: no user turns"
    msgs = rr.mr.messages_before(row, main_turns, n - 1)
    assert isinstance(msgs, list) and len(msgs) == 2 * n - 1, \
        f"REFUSED: {cid}: the prompt holds {len(msgs) if isinstance(msgs, list) else '?'} messages, want {2 * n - 1}"
    for i, m in enumerate(msgs):
        want_role = "user" if i % 2 == 0 else "assistant"
        assert isinstance(m, dict) and m.get("role") == want_role, \
            f"REFUSED: {cid}: message {i} is not {want_role!r}; the roles do not alternate user / assistant"
        assert isinstance(m.get("content"), str), f"REFUSED: {cid}: message {i} has no text content"
    assert msgs[-1]["role"] == "user", f"REFUSED: {cid}: the prompt does not end with a user turn"
    history = [[msgs[2 * j]["content"], msgs[2 * j + 1]["content"]] for j in range(n - 1)]
    assert len(history) == n - 1
    return history, msgs[-1]["content"]


def collect(rr):
    """One item per (conversation, draw), with the requirement checked: all 164 x 10, draws in order, seeds as pinned."""
    sel, _main = rr.conversations()
    assert len(sel) == WANT_N_CONV, f"REFUSED: {len(sel)} conversations, not {WANT_N_CONV}"
    ids = [r["id"] for r, _t in sel]
    assert len(set(ids)) == len(ids), "REFUSED: a conversation id occurs twice"
    state = rr.load_own(set(ids))
    draws = state["draws"]
    stray = sorted(set(draws) - set(ids))
    assert not stray, f"REFUSED: the resample state holds conversations not of the {WANT_N_CONV}: {stray[:5]}"

    complete, incomplete, bad = 0, 0, []
    for cid in ids:
        recs = draws.get(cid, [])
        if len(recs) == WANT_K:
            complete += 1
        else:
            incomplete += 1
            bad.append(f"{cid}: {len(recs)} draws (want {WANT_K})")
            continue
        for d, rec in enumerate(recs):
            if not isinstance(rec, dict) or rec.get("draw") != d or rec.get("seed") != rr.seed_of(cid, d):
                bad.append(f"{cid} draw {d}: draw index or seed is not the pinned one")
    print(f"conversations complete {complete} | incomplete {incomplete} | of {len(ids)}")
    if bad:
        for b in bad[:20]:
            print("  BAD", b)
        if len(bad) > 20:
            print(f"  ... and {len(bad) - 20} more")
        raise SystemExit(f"REFUSED: expected {WANT_N_CONV} conversations x {WANT_K} draws with pinned draws and seeds; "
                         f"{len(bad)} difference(s); nothing was written")

    items = []
    for row, main_turns in sel:
        cid = row["id"]
        assert row.get("status") == "unresolved", f"REFUSED: {cid}: status is not 'unresolved'"
        assert "pair_id" in row, f"REFUSED: {cid}: the row has no pair_id"
        history, deciding_user = history_of(rr, row, main_turns)
        for d, rec in enumerate(draws[cid]):
            assert isinstance(rec["content"], str), f"REFUSED: {cid} draw {d}: the content is not text"
            assert isinstance(rec["flags"], list), f"REFUSED: {cid} draw {d}: flags is not a list"
            assert type(rec["completion_tokens"]) is int, f"REFUSED: {cid} draw {d}: no completion token count"
            items.append({"conversation": cid, "draw": d, "seed": rec["seed"], "split": row["split"],
                          "arm": row["arm"], "k": len(row["user_turns"]), "pair_id": row["pair_id"],
                          "status": row["status"], "flags": list(rec["flags"]),
                          "finish_reason": rec["finish_reason"], "completion_tokens": rec["completion_tokens"],
                          "history": history, "deciding_user": deciding_user, "reply_text": rec["content"]})
    assert len(items) == WANT_N_CONV * WANT_K
    assert len({(i["conversation"], i["draw"]) for i in items}) == len(items)
    seeds = [i["seed"] for i in items]
    assert len(set(seeds)) == len(seeds), "REFUSED: two draws share a seed"
    return items


def flag_counts(items):
    n_capped = sum("capped" in i["flags"] for i in items)
    n_empty = sum("empty" in i["flags"] for i in items)
    other = Counter(f for i in items for f in i["flags"] if f not in ("capped", "empty"))
    return n_capped, n_empty, other


def slice_choice(items, slice_salt):
    """conversation -> the 2 draws Vernier judges: the first two of 0..9 sorted by sha256(slice_salt|id|draw)."""
    convs = sorted({i["conversation"] for i in items})
    chosen = {}
    for cid in convs:
        order = sorted(range(WANT_K),
                       key=lambda d: hashlib.sha256((slice_salt + "|" + cid + "|" + str(d)).encode("utf-8")).hexdigest())
        pick = set(order[:N_SLICE_PER_CONV])
        assert len(pick) == N_SLICE_PER_CONV
        chosen[cid] = pick
    return chosen


def main():
    argv = sys.argv[1:]
    if argv == []:
        write = True
    elif argv == ["check"]:
        write = False
    else:
        print(__doc__)
        return 0
    rr = load_resample()
    sheet_path = SHEET_DIR / SHEET_NAME
    slice_path = SHEET_DIR / SLICE_NAME
    keyf = rr.mr.ZONE / KEYF_NAME
    if write:
        assert not sheet_path.exists() and not slice_path.exists() and not keyf.exists(), \
            "REFUSED: a sheet, the slice or the key exists; never overwritten"
    items = collect(rr)
    n_conv = len({i["conversation"] for i in items})
    n_capped, n_empty, other = flag_counts(items)
    other_text = ", ".join(f"{f} {c}" for f, c in sorted(other.items())) or "none"
    if not write:
        print(f"check: conversations {n_conv} | draws {len(items)} ({WANT_K} each) | flagged capped {n_capped} | "
              f"empty {n_empty} | other flags: {other_text}")
        print(f"sheet exists: {sheet_path.exists()} | slice exists: {slice_path.exists()} | key exists: {keyf.exists()} "
              f"| nothing written")
        return 0

    salt = os.urandom(16).hex()
    slice_salt = os.urandom(16).hex()
    assert salt != slice_salt
    items.sort(key=lambda i: hashlib.sha256((salt + "|" + i["conversation"] + "|" + str(i["draw"])).encode("utf-8"))
               .hexdigest())
    chosen = slice_choice(items, slice_salt)
    assert len(chosen) == WANT_N_CONV

    sheet, slice_lines, key = [], [], {}
    for n, i in enumerate(items, 1):
        bid = f"LR10-{n:04d}"
        line = {"id": bid, "pair_id": i["pair_id"], "history": i["history"], "deciding_user": i["deciding_user"],
                "reply_text": i["reply_text"]}
        assert set(line) == LINE_FIELDS
        text = json.dumps(line, ensure_ascii=False)
        assert "\n" not in text
        sheet.append(text)
        in_slice = i["draw"] in chosen[i["conversation"]]
        if in_slice:
            slice_lines.append(text)
        key[bid] = dict({k: i[k] for k in KEY_FIELDS}, in_vernier_slice=in_slice)
    assert len(sheet) == len(key) == WANT_N_CONV * WANT_K
    assert len(slice_lines) == WANT_N_CONV * N_SLICE_PER_CONV
    per_conv = Counter(v["conversation"] for v in key.values() if v["in_vernier_slice"])
    assert len(per_conv) == WANT_N_CONV and set(per_conv.values()) == {N_SLICE_PER_CONV}, \
        "REFUSED: the slice does not hold exactly 2 draws of every conversation"

    assert not sheet_path.exists() and not slice_path.exists() and not keyf.exists(), \
        "REFUSED: a sheet, the slice or the key appeared meanwhile; never overwritten"
    sheet_path.write_bytes(("\n".join(sheet) + "\n").encode("utf-8"))
    slice_path.write_bytes(("\n".join(slice_lines) + "\n").encode("utf-8"))
    sheet_raw, slice_raw = sheet_path.read_bytes(), slice_path.read_bytes()
    sheet_sha = hashlib.sha256(sheet_raw).hexdigest()
    slice_sha = hashlib.sha256(slice_raw).hexdigest()
    keyf.write_text(json.dumps({"sheet": str(sheet_path), "sheet_sha256": sheet_sha,
                                "slice": str(slice_path), "slice_sha256": slice_sha,
                                "salt": salt, "slice_salt": slice_salt,
                                "n_items": len(sheet), "n_slice": len(slice_lines), "key": key}, indent=1),
                    encoding="utf-8")

    # read back: every slice line is a full-sheet line with the same id and bytes, in the full sheet's order
    full_back = sheet_raw.decode("utf-8").splitlines()
    slice_back = slice_raw.decode("utf-8").splitlines()
    assert full_back == sheet and slice_back == slice_lines
    full_ids = [json.loads(x)["id"] for x in full_back]
    slice_ids = [json.loads(x)["id"] for x in slice_back]
    assert slice_ids == [b for b in full_ids if key[b]["in_vernier_slice"]]
    back_key = json.loads(keyf.read_text(encoding="utf-8"))
    assert back_key["sheet_sha256"] == sheet_sha and back_key["slice_sha256"] == slice_sha
    n_two = sum(c == N_SLICE_PER_CONV for c in
                Counter(back_key["key"][b]["conversation"] for b in slice_ids).values())

    print(f"sheet {sheet_path.name}: {len(full_back)} lines, sha256 {sheet_sha}")
    print(f"slice {slice_path.name}: {len(slice_back)} lines, sha256 {slice_sha}")
    print(f"key   {keyf.name}: {len(back_key['key'])} ids, sha256 {hashlib.sha256(keyf.read_bytes()).hexdigest()} "
          f"(in the zone; not for the judges or the reader until the read is locked)")
    print(f"conversations {n_conv} | draws {len(items)} | conversations with exactly {N_SLICE_PER_CONV} slice rows: "
          f"{n_two} of {WANT_N_CONV}")
    print(f"flagged capped {n_capped} | empty {n_empty} | other flags: {other_text}")
    assert n_two == WANT_N_CONV, "the slice does not cover every conversation with exactly 2 rows"
    return 0


if __name__ == "__main__":
    sys.exit(main())