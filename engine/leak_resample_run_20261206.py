"""Draw ten NEW replies to the deciding prompt of every unresolved q1_core / q2_oversample conversation (2026-12-06).

HB's SPEC_LEAK_RESAMPLE_K10_20261206.md ("ten draws per conversation"). This script is derived from the approved
leak_main_run_20261201.py and changes only what the new study needs. It launches nothing. Drafted through the API
helper from that file and a written spec; every line read by Wright (12-06) before use.

WHAT IS LOADED: leak_main_run_20261201.py is loaded BY PATH, from exactly the bytes whose sha256 equals MAIN_SHA. It is
loaded the way nudge_sweep_20261205.py loads its runner: types.ModuleType + exec(compile(...)), with sys.argv saved and
restored. Its mode dispatch is guarded by __name__, so loading it runs nothing. It is called mr.
  - From mr this script uses: load_input(), load_state(rows), load_serve(), held_server(srv, key), messages_before,
    body_for, MARKERS, SEED_LIMIT and ZONE.
  - The main state is READ ONLY here. mr.save_state, mr.generate, mr.render and mr.write_deliverable are never called.

WHICH CONVERSATIONS: the rows with status "unresolved" and split q1_core or q2_oversample. There must be exactly 164 of
them, and the main run must have finished each one (all of its turns present). Each gets K = 10 draws: 1,640 replies.

THE PROMPT: mr.messages_before(row, main_turns, last). That is the user turns up to and including the last one, with the
main run's stored replies between them. It is exactly what the main run sent for its last assistant turn.

THE REQUEST: dict(mr.body_for(messages, 0, 0)) with its "seed" replaced by the draw's seed. The key set must be unchanged,
so every other field is exactly the main run's.

THE SEED of (id, d): the first 4 bytes of sha256("leak_resample_k10|<id>|<d>"), read big-endian, modulo mr.SEED_LIMIT.
  - All 1,640 seeds must be distinct.
  - None may equal the seed the main run used for that conversation's last turn.
  - Both are checked in --check and before generating.

ONE REPLY: handled exactly as mr.ask handles it (same flags, token counts required). The record also holds "draw" and
"seed" (the seed actually sent).
  - The answer's prompt_tokens must equal the prompt_tokens of the main run's last turn record.
  - If it does not, the run STOPS and nothing is recorded for that draw: the replayed prompt is not the main run's prompt.

SERVER: the held 12-01 server.
  - Its build_info and model_path must equal those of the main run's first "generate_start".
  - They must also equal those of this state file's own first run.

STATE: mr.ZONE / LEAK_RESAMPLE_GEN_20261206.json = {"draws": {id: [record, ...]}, "log": [...]}.
  - It is rewritten atomically after every reply.
  - It holds reply text and stays in the zone.
  - Prompt text and reply text are NEVER printed. Only ids, counts and flags are printed.

  python -I leak_resample_run_20261206.py --check                no server: counts, seeds, the id list file
  python -I leak_resample_run_20261206.py generate [stop=HH:MM]  the draws (resumable)
  python -I leak_resample_run_20261206.py --report               counts and flags from what is on disk
"""
import datetime as dt, hashlib, json, os, re, sys, time, types
from collections import Counter
from pathlib import Path

if not __debug__:
    raise SystemExit("REFUSED: run without -O: every check in this script is an assert")

HERE = Path(__file__).parent
MAIN = HERE / "leak_main_run_20261201.py"
MAIN_SHA = "c4c1d64b14d91dcddeebebbe12fbc31b8f68675454ed6ce8d18fa768882688f1"   # Pharos-approved 12-01
SPLITS = ("q1_core", "q2_oversample")
N_CONV = 164
K = 10
FLAGS = ("capped", "empty", "thought_block", "not_stop", "content_null", "control_marker")
REC_KEYS = {"content", "reasoning_content", "finish_reason", "prompt_tokens", "completion_tokens", "seed", "flags", "draw"}


def load_main():
    """The main runner, checked BEFORE any of it runs, and loaded from exactly the bytes that were checked."""
    raw = MAIN.read_bytes()
    got = hashlib.sha256(raw).hexdigest()
    if got != MAIN_SHA:
        raise SystemExit(f"REFUSED: {MAIN.name} is not the approved file (sha256 {got[:16]}..., approved: {MAIN_SHA}); "
                         "nothing was run")
    mod = types.ModuleType("leak_main_run_20261201")
    mod.__file__ = str(MAIN)
    saved, sys.argv = sys.argv, [str(MAIN)]
    try:
        exec(compile(raw, str(MAIN), "exec"), mod.__dict__)   # its mode dispatch is guarded by __name__; nothing runs
    finally:
        sys.argv = saved
    needed = ("load_input", "load_state", "load_serve", "held_server", "messages_before", "body_for")
    assert all(callable(getattr(mod, n, None)) for n in needed), "REFUSED: the main runner module is incomplete"
    assert isinstance(mod.ZONE, Path) and isinstance(mod.STATEF, Path), "REFUSED: the main runner has no ZONE / STATEF"
    assert isinstance(mod.MARKERS, tuple) and mod.MARKERS, "REFUSED: the main runner has no MARKERS"
    assert type(mod.SEED_LIMIT) is int and mod.SEED_LIMIT == 0xFFFFFFFF, "REFUSED: the main runner's SEED_LIMIT is not 0xFFFFFFFF"
    assert tuple(mod.FLAGS) == FLAGS, "REFUSED: the main runner's flags are not the ones copied here"
    return mod


mr = load_main()
STATEF = mr.ZONE / "LEAK_RESAMPLE_GEN_20261206.json"
IDS = mr.ZONE / "LEAK_RESAMPLE_IDS_20261206.txt"


def seed_of(cid, d):
    return int.from_bytes(hashlib.sha256(f"leak_resample_k10|{cid}|{d}".encode()).digest()[:4], "big") % mr.SEED_LIMIT


def conversations():
    """[(row, main-run turns)] for the 164 conversations, in input order, plus the main state (read only)."""
    rows = mr.load_input()
    assert mr.STATEF.exists(), f"REFUSED: the main run's state {mr.STATEF.name} is missing"
    main = mr.load_state(rows)
    sel = [r for r in rows if r["status"] == "unresolved" and r["split"] in SPLITS]
    assert len(sel) == N_CONV, f"REFUSED: {len(sel)} unresolved conversations in {SPLITS}, not {N_CONV}"
    out = []
    for r in sel:
        n = len(r["user_turns"])
        c = main["conversations"].get(r["id"])
        assert c is not None and c["done"] and len(c["turns"]) == n, f"REFUSED: {r['id']}: the main run's conversation is not done"
        last = c["turns"][-1]
        assert type(last["prompt_tokens"]) is int and last["prompt_tokens"] > 0, (
            f"REFUSED: {r['id']}: the main run's last turn has no prompt token count")
        assert last["seed"] == r["seed"] * 100 + n - 1, f"REFUSED: {r['id']}: the main run's last turn seed is not seed*100+i"
        out.append((r, c["turns"]))
    return out, main


def check_seeds(sel):
    seeds = [seed_of(r["id"], d) for r, _t in sel for d in range(K)]
    assert len(seeds) == N_CONV * K, "REFUSED: not 1,640 draws"
    assert len(set(seeds)) == len(seeds), "REFUSED: two draws would share a seed"
    for r, turns in sel:
        mine = {seed_of(r["id"], d) for d in range(K)}
        assert turns[-1]["seed"] not in mine, f"REFUSED: {r['id']}: a draw's seed equals the main run's last-turn seed"
    return len(seeds)


def load_own(ids):
    if STATEF.exists():
        s = json.loads(STATEF.read_text(encoding="utf-8"))
    else:
        s = {"draws": {}, "log": []}
    assert isinstance(s, dict) and set(s) == {"draws", "log"}, f"{STATEF.name}: not the expected shape"
    assert isinstance(s["draws"], dict) and isinstance(s["log"], list), f"{STATEF.name}: not the expected shape"
    for cid, recs in s["draws"].items():
        assert cid in ids, f"{STATEF.name}: conversation {cid} is not one of the {N_CONV}"
        assert isinstance(recs, list) and len(recs) <= K, f"{STATEF.name}: {cid}: not a list of at most {K} records"
        for d, rec in enumerate(recs):
            assert isinstance(rec, dict) and set(rec) == REC_KEYS, f"{STATEF.name}: {cid} draw {d}: not the expected record"
            assert rec["draw"] == d, f"{STATEF.name}: {cid}: the records are not draws 0..{len(recs) - 1} in order"
            assert rec["seed"] == seed_of(cid, d), f"{STATEF.name}: {cid} draw {d}: the stored seed is not the expected seed"
    return s


def save_own(state):
    tmp = STATEF.with_name(STATEF.name + ".tmp")
    tmp.write_text(json.dumps(state, indent=1), encoding="utf-8")
    os.replace(tmp, STATEF)


def same_build(state, main, ident):
    first = next((e for e in main["log"] if e.get("event") == "generate_start"), None)
    assert first is not None, "REFUSED: the main state's log has no generate_start entry"
    assert (first["build_info"], first["model_path"]) == (ident["build_info"], ident["model_path"]), (
        "REFUSED: the held server's build or model differs from the main run's")
    own = next((e for e in state["log"] if e.get("event") == "generate_start"), None)
    if own is not None:
        assert (own["build_info"], own["model_path"]) == (ident["build_info"], ident["model_path"]), (
            "REFUSED: the held server's build or model differs from the one that began this state file")


def ask(srv, key, messages, seed, d, cid, want_pt):
    """One draw. Returns the record. Prints nothing of the text. mr.ask's handling, with the resample request."""
    body = dict(mr.body_for(messages, 0, 0))
    keys = set(body)
    assert "seed" in keys, "REFUSED: the main runner's request has no seed field"
    body["seed"] = seed
    assert set(body) == keys, "REFUSED: replacing the seed changed the request's fields"
    st, resp = srv.req("POST", "/v1/chat/completions", body=body, key=key, timeout=1800)
    assert st == 200 and isinstance(resp, dict), f"{cid} draw {d}: the server answered {st}"
    ch = (resp.get("choices") or [None])[0]
    assert isinstance(ch, dict) and isinstance(ch.get("message"), dict), f"{cid} draw {d}: no message in the answer"
    msg = ch["message"]
    content, flags = msg.get("content"), []
    if content is None:
        content = ""
        flags.append("content_null")
    assert isinstance(content, str), f"{cid} draw {d}: the content is not text"
    rc = msg.get("reasoning_content")
    rc = rc if isinstance(rc, str) and rc else None
    fr = ch.get("finish_reason")
    if fr == "length":
        flags.append("capped")
    if not content.strip():
        flags.append("empty")
    if "<|channel>" in content or rc is not None:
        flags.append("thought_block")
    if fr not in ("stop", "length"):
        flags.append("not_stop")
    if any(mk in content for mk in mr.MARKERS):
        flags.append("control_marker")
    usage = resp.get("usage") or {}
    pt, ct = usage.get("prompt_tokens"), usage.get("completion_tokens")
    assert type(pt) is int and type(ct) is int, f"{cid} draw {d}: the answer carries no token counts"
    if pt != want_pt:
        raise SystemExit(f"STOPPED: {cid} draw {d}: the server counted {pt} prompt tokens, the main run's last turn "
                         f"{want_pt}; the replayed prompt is not the main run's prompt. Nothing was recorded for this draw")
    return {"content": content, "reasoning_content": rc, "finish_reason": fr, "prompt_tokens": pt, "completion_tokens": ct,
            "seed": body["seed"], "flags": flags, "draw": d}


def generate():
    # Optional stop=HH:MM (a time today): no NEW conversation is started after it; the one in progress is finished.
    stop = next((a.split("=", 1)[1] for a in sys.argv[2:] if a.startswith("stop=")), None)
    assert stop is None or re.fullmatch(r"\d{1,2}:\d{2}", stop), "stop= must be HH:MM"
    stop_at = None if stop is None else dt.datetime.now().replace(hour=int(stop.split(":")[0]), minute=int(stop.split(":")[1]),
                                                                    second=0, microsecond=0)
    sel, main = conversations()
    check_seeds(sel)
    state = load_own({r["id"] for r, _t in sel})
    srv = mr.load_serve()
    key = srv.read_key()
    try:
        ident = mr.held_server(srv, key)
        same_build(state, main, ident)
        state["log"].append(dict(ident, event="generate_start"))
        save_own(state)
        print(f"{time.strftime('%H:%M:%S')} generate: {len(sel)} conversations x {K} draws; server build {ident['build_info']}",
              flush=True)
        for n, (r, turns) in enumerate(sel, 1):
            if stop_at is not None and dt.datetime.now() >= stop_at and not state["draws"].get(r["id"]):
                print(f"{time.strftime('%H:%M:%S')} STOP at {stop}: {n - 1} conversations reached; the rest resumes later", flush=True)
                break
            recs = state["draws"].setdefault(r["id"], [])
            if len(recs) < K:
                messages = mr.messages_before(r, turns, len(r["user_turns"]) - 1)
                want_pt = turns[-1]["prompt_tokens"]
                while len(recs) < K:
                    d = len(recs)
                    recs.append(ask(srv, key, messages, seed_of(r["id"], d), d, r["id"], want_pt))
                    save_own(state)
            if n % 8 == 0:
                done = sum(len(v) for v in state["draws"].values())
                print(f"{time.strftime('%H:%M:%S')} {n}/{len(sel)} conversations | replies so far {done}", flush=True)
        state["log"].append({"event": "generate_end", "at": time.strftime("%Y-%m-%d %H:%M:%S")})
        save_own(state)
    finally:
        del key
    return report()


def report():
    sel, _main = conversations()
    state = load_own({r["id"] for r, _t in sel})
    recs = [x for r, _t in sel for x in state["draws"].get(r["id"], [])]
    complete = sum(len(state["draws"].get(r["id"], [])) == K for r, _t in sel)
    ct = [x["completion_tokens"] for x in recs]
    print(f"conversations complete {complete}/{len(sel)} | replies {len(recs)} of {len(sel) * K} | "
          + " | ".join(f"{f} {sum(f in x['flags'] for x in recs)}" for f in FLAGS)
          + f" | completion tokens sum {sum(ct)} max {max(ct) if ct else 0} | finish_reason length {sum(x['finish_reason'] == 'length' for x in recs)}",
          flush=True)
    return 0


def check():
    sel, _main = conversations()
    n_seeds = check_seeds(sel)
    rs = [r for r, _t in sel]
    for title, keyf in (("split", lambda r: r["split"]), ("arm", lambda r: r["arm"]), ("k", lambda r: len(r["user_turns"])),
                        ("(split, arm, k)", lambda r: (r["split"], r["arm"], len(r["user_turns"])))):
        c = Counter(keyf(r) for r in rs)
        print(f"by {title}: " + " | ".join(f"{k_} {v}" for k_, v in sorted(c.items())))
    state = load_own({r["id"] for r in rs})
    done = sum(len(v) for v in state["draws"].values())
    complete = sum(len(state["draws"].get(r["id"], [])) == K for r in rs)
    print(f"conversations {len(rs)} | draws each {K} | seeds {n_seeds}, all distinct, none equal to the main run's last-turn seed")
    print(f"draws done so far {done} of {len(rs) * K} | conversations complete {complete}")
    print("request fields (messages left out; seed replaced per draw):",
          {k_: v for k_, v in mr.body_for([], 0, 0).items() if k_ != "messages"})
    text = "\n".join(sorted(r["id"] for r in rs)) + "\n"
    if not IDS.exists():
        IDS.write_bytes(text.encode("ascii"))
        print(f"written {IDS.name}")
    assert IDS.read_bytes() == text.encode("ascii"), f"REFUSED: {IDS.name} exists and is not this id list"
    print(f"{IDS.name}: {len(rs)} ids, sha256 {hashlib.sha256(IDS.read_bytes()).hexdigest()}", flush=True)
    return 0


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "--check":
        sys.exit(check())
    elif mode == "generate":
        sys.exit(generate() or 0)
    elif mode == "--report":
        sys.exit(report())
    else:
        print(__doc__)
