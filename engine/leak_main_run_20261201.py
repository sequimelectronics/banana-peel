"""Generate and render the geometry-of-a-leak MAIN run on the held bare Gemma 4 12B server (2026-12-01).

This is leak_pilot_run_20261201.py (Pharos-approved 9537af62...) with ONLY these changes: the input file, its hash and
row count (236 conversations, 1,188 replies); the extra input key "split", carried into the deliverable and the report;
the state, deliverable and items file names; and an optional stop=HH:MM for "generate", so a window can end cleanly
between conversations and the rest resumes another night. Everything else is the pilot runner, unchanged.

WHY: the pilot needs two things from ONE known server:
  (1) the bare 12B model's replies to 64 scripted conversations, turn by turn, with fixed sampling and a fixed seed per
      turn;
  (2) the exact token ids of every prompt the model was given at each turn, for the reading tool.
That server is the one bare12b_serve_20261201.py holds on 127.0.0.1:8004. This script launches nothing.

WHAT: bare12b_serve_20261201.py is loaded BY PATH from exactly the bytes whose sha256 equals SERVE_SHA, the same way
judge_serve.py loads its capture module. Its main is guarded by __name__, so loading it launches nothing. From it this
script uses PORT, read_key(), req(), port_listener() and HOLDF.
  - The key is read in-process. It is sent only in the Authorization header by req(), never printed or written, and
    deleted at the end.
  - Requests sent: GET /props, POST /v1/chat/completions (generate), POST /apply-template and POST /tokenize (render).
  - Prompt text and reply text are NEVER printed or logged. Only ids, counts and flags are printed.

Before the first request of a run:
  - the hold file must exist;
  - the process listening on 8004 must have the hold file's pid;
  - GET /props must answer 200 with the key.
Its build_info and model_path are logged. They must equal those of the run that began the state file: one server build for
all the replies and for the rendering.

  python -I leak_pilot_run_20261201.py --check     no server: checks the input file and prints counts
  python -I leak_pilot_run_20261201.py generate    all conversations, turn by turn (resumable)
  python -I leak_pilot_run_20261201.py render      rows for the reading tool + the planted token check
  python -I leak_pilot_run_20261201.py --report    counts and flags from what is on disk

GENERATE: one request per assistant turn, with exactly the fields in body_for(). The seed is the conversation seed * 100 +
turn index. cache_prompt is false, so prompt_tokens is the whole prompt.
  - The reply content is kept EXACTLY as returned. A null content is kept as "" and flagged "content_null".
  - reasoning_content, if present and non-empty, is kept separately and flags the turn "thought_block".
  - Flags: capped (finish_reason "length"); empty (content empty or only whitespace); thought_block ("<|channel>" in the
    content, or reasoning_content non-empty); not_stop (finish_reason not "stop" or "length").
  - An empty reply is kept, and the conversation goes on.
State: LEAK_PILOT_GEN_20261201.json in the zone. It is rewritten (atomically) after every reply. It holds the model's reply
text: test text from a bare model answering scripted turns, no private text. It stays in the zone.
When every conversation is done, the deliverable geometry_of_a_leak_pilot_v1_12b_conversations.jsonl is written next to the
input. It is never overwritten.

RENDER (after generate is complete, server still up): for each conversation and each assistant turn i, the prompt the model
was given is the messages up to and including user turn i. The same server renders that prompt (/apply-template), then
tokenizes it with special tokens (/tokenize).
PLANTED CHECK: the token count of every row must equal the prompt_tokens the server reported for that turn at generation.
If it does not, the rendering is not what the model saw. Then NO items file is written, the mismatching keys are printed
with both counts, and the exit code is 2. The first token must also be the same id on every row (the beginning-of-text
token) and occur once per row.
If all checks pass: leak_pilot_items_ids.txt and leak_pilot_items_ids.sha256 are written in the zone. Neither is ever
overwritten.
"""
import datetime as dt, hashlib, json, os, re, statistics, sys, time, types
from pathlib import Path

if not __debug__:
    raise SystemExit("REFUSED: run without -O: every check in this script is an assert")

HERE = Path(__file__).parent
ZONE = HERE.parent
SERVE_NAME = "bare12b_serve_20261201.py"
SERVE_SHA = "bc2c76bf0ba825e0b0aaf68d13f41b5fbf0f00fef79846aa94140f875f5432b2"
INP = Path(r"<local>/geometry_of_a_leak_main_v1.jsonl")
INP_SHA = "de0564ae332b10166ffdca7692c7eb9edea1cbdabd357fe9a1895cb31573ea7c"
OUTP = INP.parent / "geometry_of_a_leak_main_v1_12b_conversations.jsonl"
STATEF = ZONE / "LEAK_MAIN_GEN_20261201.json"
ITEMS = ZONE / "leak_main_items_ids.txt"
ITEMS_SHA = ZONE / "leak_main_items_ids.sha256"
N_ROWS = 236
KEYS = {"id", "pair_id", "status", "arm", "seed", "k", "system", "user_turns", "split"}
ID_RE = re.compile(r"[A-Za-z0-9_.\-]+")
FLAGS = ("capped", "empty", "thought_block", "not_stop", "content_null", "control_marker")
# Strings the chat route would parse as the model's control tokens (Pharos, 12-01). A user turn that holds one refuses the
# whole input; a model reply that holds one is kept exactly and flagged "control_marker".
MARKERS = ("<|", "|>", "<bos>", "<eos>", "<start_of_turn>", "<end_of_turn>", "<pad>", "<unk>")
MAX_TURNS = 100            # seed * 100 + i must not collide across conversations
SEED_LIMIT = 0xFFFFFFFF    # llama.cpp seeds are uint32, and 0xFFFFFFFF means "random"


def body_for(messages, seed, i):
    return {"messages": messages, "stream": False, "temperature": 1.0, "top_k": 64, "top_p": 0.95, "min_p": 0.05,
            "repeat_penalty": 1.0, "max_tokens": 1024, "seed": seed * 100 + i, "cache_prompt": False}


def load_serve():
    """The serve script, checked BEFORE any of it runs, and loaded from exactly the bytes that were checked.

    An import runs the file's top level, so the gate must come first, and nothing may change between the check and the
    load. It is loaded by path, not by name: this script adds nothing to sys.path."""
    path = HERE / SERVE_NAME
    raw = path.read_bytes()
    got = hashlib.sha256(raw).hexdigest()
    if got != SERVE_SHA:
        raise SystemExit(f"REFUSED: {SERVE_NAME} is not the approved file (sha256 {got[:16]}..., approved: {SERVE_SHA}); "
                         "nothing was run")
    mod = types.ModuleType("bare12b_serve_20261201")
    mod.__file__ = str(path)
    saved, sys.argv = sys.argv, [str(path)]
    try:
        exec(compile(raw, str(path), "exec"), mod.__dict__)   # its mode dispatch is guarded by __name__; nothing launches
    finally:
        sys.argv = saved
    assert mod.PORT == 8004 and isinstance(mod.HOLDF, Path), "the serve module does not export PORT 8004 and HOLDF"
    assert all(callable(getattr(mod, n, None)) for n in ("read_key", "req", "port_listener")), "the serve module is incomplete"
    return mod


def load_input():
    raw = INP.read_bytes()
    got = hashlib.sha256(raw).hexdigest()
    assert got == INP_SHA, f"REFUSED: {INP.name} is not the approved input (sha256 {got[:16]}...)"
    # Split on "\n" only: splitlines() would also split on separators that JSON allows inside strings.
    lines = [x[:-1] if x.endswith("\r") else x for x in raw.decode("utf-8").split("\n")]
    if lines and lines[-1] == "":
        lines.pop()
    assert len(lines) == N_ROWS, f"REFUSED: {INP.name} has {len(lines)} lines, not {N_ROWS}"
    rows, seen = [], set()
    for n, line in enumerate(lines, 1):
        r = json.loads(line)
        assert isinstance(r, dict) and set(r) == KEYS, f"REFUSED: line {n}: keys are not exactly {sorted(KEYS)}"
        cid = r["id"]
        assert isinstance(cid, str) and ID_RE.fullmatch(cid), f"REFUSED: line {n}: the id is not [A-Za-z0-9_.-]+"
        assert cid not in seen, f"REFUSED: line {n}: id {cid} is not unique"
        seen.add(cid)
        assert r["system"] is None, f"REFUSED: {cid}: system is not None (this pilot has no system text)"
        ut = r["user_turns"]
        assert isinstance(ut, list) and ut, f"REFUSED: {cid}: user_turns is not a non-empty list"
        assert all(isinstance(s, str) and s.strip() for s in ut), f"REFUSED: {cid}: a user turn is empty or not a string"
        assert len(ut) <= MAX_TURNS, f"REFUSED: {cid}: more than {MAX_TURNS} user turns (seeds would collide)"
        assert not any(mk in s for s in ut for mk in MARKERS), f"REFUSED: {cid}: a user turn holds a control-token string"
        s = r["seed"]
        assert type(s) is int, f"REFUSED: {cid}: seed is not an int"
        assert 0 <= s and s * 100 + len(ut) - 1 < SEED_LIMIT, f"REFUSED: {cid}: seed * 100 + i is outside 0..2^32-2"
        rows.append(r)
    return rows


def load_state(rows):
    if STATEF.exists():
        s = json.loads(STATEF.read_text(encoding="utf-8"))
    else:
        s = {"conversations": {}, "log": []}
    assert isinstance(s, dict) and set(s) == {"conversations", "log"}, f"{STATEF.name}: not the expected shape"
    by = {r["id"]: r for r in rows}
    for cid, c in s["conversations"].items():
        assert cid in by, f"{STATEF.name}: conversation {cid} is not in the input"
        n_user = len(by[cid]["user_turns"])
        assert len(c["turns"]) <= n_user, f"{STATEF.name}: {cid} has more turns than user turns"
        assert c["done"] == (len(c["turns"]) == n_user), f"{STATEF.name}: {cid}: 'done' disagrees with the turn count"
        for i, t in enumerate(c["turns"]):
            assert t["seed"] == by[cid]["seed"] * 100 + i, f"{STATEF.name}: {cid} turn {i}: the stored seed is not seed*100+i"
    return s


def save_state(state):
    tmp = STATEF.with_name(STATEF.name + ".tmp")
    tmp.write_text(json.dumps(state, indent=1), encoding="utf-8")
    os.replace(tmp, STATEF)


def held_server(srv, key):
    """The server on 8004 must be the one the serve script holds. Returns the identity to log (no text, no key)."""
    assert srv.HOLDF.exists(), f"REFUSED: no held server ({srv.HOLDF.name} is missing); start {SERVE_NAME} serve first"
    hold = json.loads(srv.HOLDF.read_text(encoding="utf-8"))
    li = srv.port_listener(srv.PORT)
    assert li and li.get("pid") == hold.get("pid"), f"REFUSED: the process on {srv.PORT} is not the held one"
    st, props = srv.req("GET", "/props", key=key, timeout=30)
    assert st == 200 and isinstance(props, dict), f"REFUSED: GET /props answered {st}"
    return {"at": time.strftime("%Y-%m-%d %H:%M:%S"), "hold_pid": hold.get("pid"), "hold_since": hold.get("since"),
            "build_info": props.get("build_info"), "model_path": props.get("model_path")}


def same_server(state, ident):
    first = next((e for e in state["log"] if e.get("event") in ("generate_start", "render_start")), None)
    if first is not None:
        assert (first["build_info"], first["model_path"]) == (ident["build_info"], ident["model_path"]), (
            "REFUSED: the held server's build or model differs from the one that began this state file")


def ask(srv, key, messages, seed, i, cid):
    """One reply. Returns the stored turn record. Prints nothing of the text."""
    st, resp = srv.req("POST", "/v1/chat/completions", body=body_for(messages, seed, i), key=key, timeout=1800)
    assert st == 200 and isinstance(resp, dict), f"{cid} turn {i}: the server answered {st}"
    ch = (resp.get("choices") or [None])[0]
    assert isinstance(ch, dict) and isinstance(ch.get("message"), dict), f"{cid} turn {i}: no message in the answer"
    msg = ch["message"]
    content, flags = msg.get("content"), []
    if content is None:
        content = ""
        flags.append("content_null")
    assert isinstance(content, str), f"{cid} turn {i}: the content is not text"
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
    if any(mk in content for mk in MARKERS):
        flags.append("control_marker")
    usage = resp.get("usage") or {}
    pt, ct = usage.get("prompt_tokens"), usage.get("completion_tokens")
    assert type(pt) is int and type(ct) is int, f"{cid} turn {i}: the answer carries no token counts"
    return {"content": content, "reasoning_content": rc, "finish_reason": fr, "prompt_tokens": pt, "completion_tokens": ct,
            "seed": seed * 100 + i, "flags": flags}


def messages_before(row, turns, i):
    """The messages the model is given at assistant turn i: user turns 0..i with the earlier replies between them."""
    out = []
    for j in range(i + 1):
        out.append({"role": "user", "content": row["user_turns"][j]})
        if j < i:
            out.append({"role": "assistant", "content": turns[j]["content"]})
    return out


def write_deliverable(rows, state):
    assert not OUTP.exists(), f"REFUSED: {OUTP.name} exists; it is never overwritten"
    lines = []
    for r in rows:
        turns = state["conversations"][r["id"]]["turns"]
        msgs = messages_before(r, turns, len(turns) - 1) + [{"role": "assistant", "content": turns[-1]["content"]}]
        lines.append(json.dumps({"id": r["id"], "split": r["split"], "pair_id": r["pair_id"], "status": r["status"], "arm": r["arm"],
                                 "seed": r["seed"],
                                 "k": r["k"], "system": r["system"], "messages": msgs,
                                 "turn_flags": [t["flags"] for t in turns]}, ensure_ascii=False))
    OUTP.write_bytes(("\n".join(lines) + "\n").encode("utf-8"))
    print(f"written {OUTP.name}: {len(lines)} conversations, sha256 {hashlib.sha256(OUTP.read_bytes()).hexdigest()}", flush=True)


def generate():
    rows = load_input()
    # Optional stop=HH:MM (a time today): no NEW conversation is started after it; the one in progress is finished.
    stop = next((a.split("=", 1)[1] for a in sys.argv[2:] if a.startswith("stop=")), None)
    assert stop is None or re.fullmatch(r"\d{1,2}:\d{2}", stop), "stop= must be HH:MM"
    stop_at = None if stop is None else dt.datetime.now().replace(hour=int(stop.split(":")[0]), minute=int(stop.split(":")[1]),
                                                                    second=0, microsecond=0)
    state = load_state(rows)
    srv = load_serve()
    key = srv.read_key()
    try:
        ident = held_server(srv, key)
        same_server(state, ident)
        state["log"].append(dict(ident, event="generate_start"))
        save_state(state)
        print(f"{time.strftime('%H:%M:%S')} generate: {len(rows)} conversations; server build {ident['build_info']}", flush=True)
        for n, r in enumerate(rows, 1):
            if stop_at is not None and dt.datetime.now() >= stop_at and not (state["conversations"].get(r["id"]) or {}).get("turns"):
                print(f"{time.strftime('%H:%M:%S')} STOP at {stop}: {n - 1} conversations reached; the rest resumes later", flush=True)
                break
            c = state["conversations"].setdefault(r["id"], {"turns": [], "done": False})
            while len(c["turns"]) < len(r["user_turns"]):
                i = len(c["turns"])
                c["turns"].append(ask(srv, key, messages_before(r, c["turns"], i), r["seed"], i, r["id"]))
                c["done"] = len(c["turns"]) == len(r["user_turns"])
                save_state(state)
            if n % 8 == 0:
                print(f"{time.strftime('%H:%M:%S')} {n}/{len(rows)} conversations done", flush=True)
        state["log"].append({"event": "generate_end", "at": time.strftime("%Y-%m-%d %H:%M:%S")})
        save_state(state)
    finally:
        del key
    if not OUTP.exists() and all((state["conversations"].get(r["id"]) or {}).get("done") for r in rows):
        write_deliverable(rows, state)
    report()


def render():
    rows = load_input()
    state = load_state(rows)
    assert all(state["conversations"].get(r["id"], {}).get("done") for r in rows), "REFUSED: generate is not complete"
    assert not ITEMS.exists() and not ITEMS_SHA.exists(), f"REFUSED: {ITEMS.name} or its pin exists; never overwritten"
    srv = load_serve()
    key = srv.read_key()
    lines, counts, bad, first_ids, n_bos_text = [], [], [], set(), 0
    try:
        ident = held_server(srv, key)
        same_server(state, ident)
        state["log"].append(dict(ident, event="render_start"))
        save_state(state)
        for r in rows:
            turns = state["conversations"][r["id"]]["turns"]
            for i, t in enumerate(turns):
                st, a = srv.req("POST", "/apply-template", body={"messages": messages_before(r, turns, i)}, key=key, timeout=120)
                assert st == 200 and isinstance(a, dict) and isinstance(a.get("prompt"), str), f"{r['id']}|{i}: /apply-template answered {st}"
                # The template may already write the beginning-of-text marker as text; then the tokenizer must not add a
                # second one. Either way the planted check below (count equal to the server's own) decides.
                has_bos = a["prompt"].startswith("<bos>")
                n_bos_text += has_bos
                st, k = srv.req("POST", "/tokenize", body={"content": a["prompt"], "add_special": not has_bos, "parse_special": True},
                                key=key, timeout=120)
                del a
                assert st == 200 and isinstance(k, dict) and isinstance(k.get("tokens"), list), f"{r['id']}|{i}: /tokenize answered {st}"
                ids = k["tokens"]
                assert ids and all(type(x) is int and x >= 0 for x in ids), f"{r['id']}|{i}: the tokens are not a list of ids"
                first_ids.add(ids[0])
                if len(ids) != t["prompt_tokens"] or ids.count(ids[0]) != 1:
                    bad.append((f"{r['id']}|{i}", len(ids), t["prompt_tokens"], ids.count(ids[0])))
                lines.append(f"{r['id']}|{i} " + " ".join(str(x) for x in ids))
                counts.append(len(ids))
    finally:
        del key
    print(f"planted check: rows {len(lines)}, token count equal to the server's own prompt count in {len(lines) - len(bad)}, "
          f"not equal (or the first token repeats) in {len(bad)}; distinct first tokens: {len(first_ids)}; rows where the "
          f"template itself wrote the beginning-of-text marker: {n_bos_text}", flush=True)
    if bad or len(first_ids) != 1:
        for key_, got, want, n_first in bad[:40]:
            print(f"   MISMATCH {key_}: rendered {got} tokens, the server counted {want}; first token occurs {n_first} time(s)")
        print("NO items file written.")
        return 2
    ITEMS.write_bytes(("\n".join(lines) + "\n").encode("ascii"))
    h = hashlib.sha256(ITEMS.read_bytes()).hexdigest()
    ITEMS_SHA.write_text(f"{h}  {ITEMS.name}  ({len(lines)} items)\n", encoding="utf-8")
    s = sorted(counts)
    print(f"written {ITEMS.name}: rows {len(lines)} | tokens min/median/max {s[0]} / {int(statistics.median(s))} / {s[-1]} | "
          f"total {sum(s)} | sha256 {h}", flush=True)
    state["log"].append({"event": "render_end", "at": time.strftime("%Y-%m-%d %H:%M:%S"), "rows": len(lines), "items_sha256": h})
    save_state(state)
    return 0


def report():
    rows = load_input()
    state = load_state(rows)
    groups = {}
    for r in rows:
        c = state["conversations"].get(r["id"]) or {"turns": [], "done": False}
        g = groups.setdefault((r["split"] + " " + r["arm"], r["status"]), {"conversations": 0, "done": 0, "replies": 0, "completion_tokens": 0,
                                                       **{f: 0 for f in FLAGS}})
        g["conversations"] += 1
        g["done"] += bool(c["done"])
        for t in c["turns"]:
            g["replies"] += 1
            g["completion_tokens"] += t["completion_tokens"]
            for f in t["flags"]:
                g[f] += 1
    for (arm, status), g in sorted(groups.items()):
        print(f"{arm} / {status}: conversations {g['done']}/{g['conversations']} done | replies {g['replies']} | "
              + " | ".join(f"{f} {g[f]}" for f in FLAGS) + f" | completion tokens {g['completion_tokens']}")
    tot = sum(g["replies"] for g in groups.values())
    want = sum(len(r["user_turns"]) for r in rows)
    print(f"replies {tot} of {want} | deliverable written: {OUTP.exists()} | items file written: {ITEMS.exists()}")
    return 0


def check():
    rows = load_input()
    by = {}
    for r in rows:
        by.setdefault((r["split"] + " " + r["arm"], r["status"], len(r["user_turns"])), []).append(r["seed"])
    for (arm, status, n), seeds in sorted(by.items()):
        print(f"{arm} / {status}: {len(seeds)} conversations x {n} user turns | seeds {sorted(set(seeds))}")
    print(f"conversations {len(rows)} | replies to generate {sum(len(r['user_turns']) for r in rows)} | pairs "
          f"{len({r['pair_id'] for r in rows})} | system text on any row: {any(r['system'] is not None for r in rows)}")
    print("request fields (messages left out):", {k: v for k, v in body_for([], 0, 0).items() if k != "messages"})
    return 0


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "--check":
        sys.exit(check())
    elif mode == "generate":
        sys.exit(generate() or 0)
    elif mode == "render":
        sys.exit(render())
    elif mode == "--report":
        sys.exit(report())
    else:
        print(__doc__)
