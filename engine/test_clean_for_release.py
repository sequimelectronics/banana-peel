#!/usr/bin/env python3
"""Plain-script tests for clean_for_release.py. Exits non-zero if any check fails."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT = Path(__file__).resolve().with_name("clean_for_release.py")
FAILURES = []

RULES = [
    {"id": "thing", "kind": "literal", "find": "doohicky", "replace": "[thing]"},
    {"id": "item", "kind": "regex", "find": r"whatsit-(\d+)", "replace": r"item-\1"},
    {"id": "person", "kind": "literal", "find": "Person A", "replace": "Person X"},
]
LF = b"hello doohicky\nPerson A met whatsit-42\nplain line\n"
LF_OUT = b"hello [thing]\nPerson X met item-42\nplain line\n"
CRLF, CRLF_OUT = LF.replace(b"\n", b"\r\n"), LF_OUT.replace(b"\n", b"\r\n")
NONL, NONL_OUT = b"last doohicky", b"last [thing]"
PLAIN = b"nothing to see here\n"


def check(cond, what):
    print(("ok    " if cond else "FAIL  ") + what)
    if not cond:
        FAILURES.append(what)


def run(d, rules, jobs, *extra):
    (d / "rules.json").write_text(json.dumps(rules), encoding="utf-8")
    (d / "jobs.json").write_text(json.dumps(jobs), encoding="utf-8")
    cmd = [sys.executable, str(SCRIPT), str(d / "rules.json"), str(d / "jobs.json"),
           "--report", str(d / "report.json"), *extra]
    return subprocess.run(cmd, capture_output=True, text=True)


def test_main():
    with tempfile.TemporaryDirectory() as t:
        d = Path(t)
        for name, data in [("lf.txt", LF), ("crlf.txt", CRLF), ("nonl.txt", NONL),
                           ("plain.txt", PLAIN), ("new.txt", LF)]:
            (d / name).write_bytes(data)
        jobs = [{"src": n, "dst": n.replace(".txt", ".clean.txt")}
                for n in ("lf.txt", "crlf.txt", "nonl.txt", "plain.txt")]

        p = run(d, RULES, jobs)
        check(p.returncode == 0, f"normal run succeeds ({p.stderr.strip()})")
        check((d / "lf.clean.txt").read_bytes() == LF_OUT, "LF file cleaned, LF endings kept")
        check((d / "crlf.clean.txt").read_bytes() == CRLF_OUT, "CRLF file cleaned, CRLF endings kept")
        check((d / "nonl.clean.txt").read_bytes() == NONL_OUT, "no final newline stays that way")
        check((d / "plain.clean.txt").read_bytes() == PLAIN, "untouched file copied byte for byte")
        check(len(p.stdout.strip().splitlines()) == 4, "one summary line per job")

        raw = (d / "report.json").read_text(encoding="utf-8")
        rep = {e["src_name"]: e for e in json.loads(raw)}
        check(rep["lf.txt"]["rule_counts"] == {"thing": 1, "item": 1, "person": 1},
              "literal and regex (backreference) rules counted")
        check([c["line"] for c in rep["lf.txt"]["changed_lines"]] == [1, 2], "changed lines listed")
        check(rep["crlf.txt"]["changed_lines"][0]["cleaned"] == "hello [thing]\r",
              "changed line shows cleaned text")
        check(rep["plain.txt"]["identical"] and rep["plain.txt"]["rule_counts"] == {},
              "unmatched file reported identical")
        check(not any(w in raw for w in ("doohicky", "whatsit", "Person A")),
              "report holds no original text")

        p = run(d, RULES, jobs, "--check")
        check(p.returncode == 0, "--check passes on unchanged output")

        p = run(d, RULES, jobs + [{"src": "new.txt", "dst": "new.clean.txt"}])
        check(p.returncode == 2, "existing dst without --check is refused")
        check(not (d / "new.clean.txt").exists(), "refusal writes nothing for any job")
        check((d / "lf.clean.txt").read_bytes() == LF_OUT, "refusal leaves existing dst untouched")

        (d / "lf.clean.txt").write_bytes(LF_OUT + b"tampered\n")
        p = run(d, RULES, jobs, "--check")
        check(p.returncode == 4, "--check fails with exit 4 after output is altered")


def test_idempotence_guard():
    with tempfile.TemporaryDirectory() as t:
        d = Path(t)
        (d / "a.txt").write_bytes(b"a whatsit here\n")
        rules = [{"id": "grow", "kind": "literal", "find": "whatsit", "replace": "whatsit-whatsit"}]
        p = run(d, rules, [{"src": "a.txt", "dst": "a.clean.txt"}])
        check(p.returncode == 2, "self-matching replacement trips the idempotence guard")
        check("grow" in p.stderr, "guard error names the rule id")
        check(not (d / "a.clean.txt").exists(), "guard failure writes nothing")


def test_newlines_refused():
    with tempfile.TemporaryDirectory() as t:
        d = Path(t)
        (d / "a.txt").write_bytes(b"doohicky\nwhatsit\n")
        jobs = [{"src": "a.txt", "dst": "a.clean.txt"}]
        rules = [{"id": "nl", "kind": "literal", "find": "doohicky\nwhatsit", "replace": "x"}]
        check(run(d, rules, jobs).returncode == 2, "newline in find is refused")
        rules = [{"id": "span", "kind": "regex", "find": r"doohicky\s+whatsit", "replace": "x"}]
        check(run(d, rules, jobs).returncode == 2, "regex match spanning a newline is refused")
        check(not (d / "a.clean.txt").exists(), "newline refusal writes nothing")


if __name__ == "__main__":
    test_main()
    test_idempotence_guard()
    test_newlines_refused()
    print(f"\n{len(FAILURES)} failure(s)")
    sys.exit(1 if FAILURES else 0)
