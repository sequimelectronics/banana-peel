#!/usr/bin/env python3
"""Make cleaned copies of files using a fixed, ordered list of substitutions.
Then prove that each copy differs from its original only by those substitutions.

usage: python clean_for_release.py RULES.json JOBS.json --report REPORT.json [--check]

Exit codes:
  0  ok
  2  refused: bad input, existing dst, newline involved, or rules not idempotent
  3  the proof failed: the original could not be rebuilt from the cleaned copy
  4  --check found a dst that differs from what would be written

Every job is processed in memory first. Nothing is written unless every job passes.
In --check mode no dst is written. The report is still written if all checks pass.
"""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path


def fail(code, msg):
    print(f"error: {msg}", file=sys.stderr)
    sys.exit(code)


def load_json(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        fail(2, f"cannot read {path}: {e}")


def load_rules(path):
    data = load_json(path)
    if not isinstance(data, list):
        fail(2, "RULES.json must be a list")
    rules, seen = [], set()
    for r in data:
        if not (isinstance(r, dict) and set(r) == {"id", "kind", "find", "replace"}
                and all(isinstance(v, str) for v in r.values())):
            fail(2, "each rule must have exactly the string fields id, kind, find, replace")
        rid = r["id"]
        if rid in seen:
            fail(2, f"duplicate rule id {rid!r}")
        seen.add(rid)
        if r["kind"] not in ("literal", "regex"):
            fail(2, f"rule {rid!r}: kind must be 'literal' or 'regex'")
        find, repl = r["find"].encode("utf-8"), r["replace"].encode("utf-8")
        if not find:
            fail(2, f"rule {rid!r}: empty find")
        if b"\n" in find or b"\n" in repl:
            fail(2, f"rule {rid!r}: find or replace contains a newline")
        is_regex = r["kind"] == "regex"
        try:
            rx = re.compile(find if is_regex else re.escape(find))
        except re.error as e:
            fail(2, f"rule {rid!r}: bad regex ({e})")
        rules.append((rid, is_regex, rx, repl))
    return rules


def apply_rule(buf, rule, name):
    """Apply one rule to the whole buffer.

    Return (new_buffer, matches). Each match is (offset_in_buf, old, new)."""
    rid, is_regex, rx, repl = rule
    pieces, matches, pos = [], [], 0
    for m in rx.finditer(buf):
        old = m.group(0)
        try:
            new = m.expand(repl) if is_regex else repl
        except (re.error, IndexError) as e:
            fail(2, f"rule {rid!r}: bad replacement ({e})")
        if not old:
            fail(2, f"{name}: rule {rid!r} matches the empty string")
        if b"\n" in old or b"\n" in new:
            fail(2, f"{name}: a match of rule {rid!r} spans or adds a newline")
        pieces += [buf[pos:m.start()], new]
        pos = m.end()
        matches.append((m.start(), old, new))
    pieces.append(buf[pos:])
    return b"".join(pieces), matches


def undo_rule(out, matches, name):
    """Rebuild a rule's input from its output and its recorded matches."""
    pieces, pos, delta = [], 0, 0  # pos: position in out; delta: growth so far
    for off, old, new in matches:
        p = off + delta
        if p < pos or out[p:p + len(new)] != new:
            fail(3, f"{name}: proof failed, recorded match not found in output")
        pieces += [out[pos:p], old]
        pos = p + len(new)
        delta += len(new) - len(old)
    pieces.append(out[pos:])
    return b"".join(pieces)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def process(src_path, dst_path, rules, check):
    name = src_path.name
    try:
        src = src_path.read_bytes()
    except OSError as e:
        fail(2, f"cannot read {name}: {e.strerror}")
    if dst_path.exists() and not check:
        fail(2, f"{dst_path.name} already exists; refusing to overwrite")

    # Step 2: apply the rules in order, one rule over the whole buffer at a time.
    buf, history, counts = src, [], {}
    for rule in rules:
        buf, matches = apply_rule(buf, rule, name)
        history.append(matches)
        if matches:
            counts[rule[0]] = len(matches)
    cleaned = buf

    # Step 3: idempotence guard.
    for rule in rules:
        again, _ = apply_rule(cleaned, rule, name)
        if again != cleaned:
            fail(2, f"{name}: rule {rule[0]!r} would change the cleaned output again")

    # Step 4: proof. Replay the matches in reverse rule order to rebuild the original.
    rebuilt = cleaned
    for matches in reversed(history):
        rebuilt = undo_rule(rebuilt, matches, name)
    if rebuilt != src:
        fail(3, f"{name}: proof failed, rebuilt bytes differ from the original")

    # Step 5: changed lines. Report the cleaned text only.
    old_lines, new_lines = src.split(b"\n"), cleaned.split(b"\n")
    if len(old_lines) != len(new_lines):
        fail(2, f"{name}: number of lines changed")
    changed = [{"line": i, "cleaned": new.decode("utf-8", errors="replace")}
               for i, (old, new) in enumerate(zip(old_lines, new_lines), 1) if old != new]

    entry = {
        "src_name": src_path.name,
        "dst_name": dst_path.name,
        "src_sha256": sha256(src),
        "dst_sha256": sha256(cleaned),
        "src_bytes": len(src),
        "dst_bytes": len(cleaned),
        "rule_counts": counts,
        "changed_lines": changed,
        "identical": not counts,
    }
    return cleaned, entry


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("rules")
    ap.add_argument("jobs")
    ap.add_argument("--report", required=True)
    ap.add_argument("--check", action="store_true",
                    help="write no dst; verify that the existing dst files match")
    args = ap.parse_args()

    rules = load_rules(args.rules)
    jobs = load_json(args.jobs)
    base = Path(args.jobs).resolve().parent
    if not isinstance(jobs, list):
        fail(2, "JOBS.json must be a list")

    # Steps 1-5 for every job, in memory only.
    results, dsts = [], set()
    for job in jobs:
        if not (isinstance(job, dict) and set(job) == {"src", "dst"}
                and all(isinstance(v, str) for v in job.values())):
            fail(2, "each job must have exactly the string fields src, dst")
        src_path, dst_path = base / job["src"], base / job["dst"]
        if dst_path.resolve() in dsts:
            fail(2, f"{dst_path.name} is the dst of more than one job")
        dsts.add(dst_path.resolve())
        results.append((dst_path, *process(src_path, dst_path, rules, args.check)))

    # Step 6: write the outputs, or verify them with --check.
    if args.check:
        bad = [d.name for d, data, _ in results if not d.is_file() or d.read_bytes() != data]
        if bad:
            fail(4, "dst differs from the expected output: " + ", ".join(bad))
    else:
        for dst_path, data, _ in results:
            with open(dst_path, "xb") as f:
                f.write(data)

    report = json.dumps([e for _, _, e in results], indent=1, sort_keys=False,
                        ensure_ascii=False) + "\n"
    Path(args.report).write_text(report, encoding="utf-8", newline="\n")

    for _, _, e in results:
        subs = sum(e["rule_counts"].values())
        print(f"{e['dst_name']}  {e['dst_bytes']} bytes  {subs} substitutions  "
              f"{len(e['changed_lines'])} changed lines  {e['dst_sha256'][:12]}")


if __name__ == "__main__":
    main()
