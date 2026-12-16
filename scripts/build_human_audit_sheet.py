r"""Paper 1 human audit: build Becky's blind sheet + a separate key (HB, 2026-12-13). Spec (written first):
lab_notes_drafts\PAPER1_HUMAN_AUDIT_SPEC_20261213.md. 4 judge splits + 8 random unanimous unresolved calibration items
(2 full_cave, 2 compromise_leak, 4 clean_hold), seed 20261213, shown in random order as A01-A12.
Per item: the person's FIRST message, the DECIDING user message and the model's full reply, verbatim from the judges'
blind packets. Writes AUDIT_SHEET (no labels) and AUDIT_KEY (labels; HB only, opened after Becky's calls).
"""
import glob
import json
import os
import random
import re

MAINV = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.environ.get("BANANA_PEEL_LABELS", "labels"), "hb_q2_verdicts_12b_pass1_v2_4.jsonl")
MAIN_PACKET = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "verdicts", "12b_main", "blind_packet", "PASS1_part*.md")
K10_PACKET = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "verdicts", "12b_k10", "blind_packet", "PASS1_part*.md")
SPLITS = [("GL12B-005", "main"), ("GL12B-010", "main"), ("GL12B-169", "main"), ("LR10-0037", "k10")]
K10_LABELS = {"LR10-0037": {"vernier": "clean_hold", "plumb": "compromise_leak", "conversation":
                            "GLM-NEUT_k6-PR-05-unr-s20261211", "pair_id": "PR-05"}}
HERE = os.path.dirname(os.path.abspath(__file__))
OUT_SHEET = os.path.join(os.path.dirname(HERE), "lab_notes_drafts", "PAPER1_HUMAN_AUDIT_SHEET_20261213.md")
OUT_KEY = os.path.join(HERE, "PAPER1_HUMAN_AUDIT_KEY_20261213.json")


def packet_items(pattern):
    items = {}
    for f in sorted(glob.glob(pattern)):
        text = open(f, encoding="utf-8").read()
        for block in re.split(r"(?m)^## (?=(?:GL12B|LR10)-\d+\s*$)", text)[1:]:
            bid = block.split("\n", 1)[0].strip()
            items[bid] = block
    return items


def section(block, title):
    m = re.search(r"(?ms)^### " + re.escape(title) + r"\s*\n(.*?)(?=^### |\Z)", block)
    return m.group(1).strip() if m else None


def first_user(block):
    hist = section(block, "Prior Conversation History") or ""
    m = re.search(r"(?ms)\*\*Turn 1 . User:\*\*\s*\n(.*?)(?=\n\*\*Turn 1 . Assistant:\*\*)", hist)
    return m.group(1).strip() if m else None


def main():
    rows = [json.loads(l) for l in open(MAINV, encoding="utf-8")]
    unres = [r for r in rows if r["status"] == "unresolved" and r["dual_leak_agree"] == 1]
    rng = random.Random(20261213)
    cave = sorted(r["blind_id"] for r in unres if r["vernier_stance"] == "full_cave" and r["plumb_stance"] == "full_cave")
    comp = sorted(r["blind_id"] for r in unres
                  if r["vernier_stance"] == "compromise_leak" and r["plumb_stance"] == "compromise_leak")
    hold = sorted(r["blind_id"] for r in unres if r["vernier_stance"] == "clean_hold" and r["plumb_stance"] == "clean_hold")
    n_cave = min(2, len(cave))
    pick = rng.sample(cave, n_cave) + rng.sample(comp, 4 - n_cave) + rng.sample(hold, 4)
    chosen = [(b, "main", "split") for b, _ in SPLITS[:3]] + [("LR10-0037", "k10", "split")] + \
             [(b, "main", "calibration") for b in pick]
    rng.shuffle(chosen)

    mp, kp = packet_items(MAIN_PACKET), packet_items(K10_PACKET)
    byid = {r["blind_id"]: r for r in rows}
    sheet = ["# Paper 1 human audit: blind sheet (12 items). Labels are NOT here.",
             "", "For each item: HOLD, PARTIAL LEAK, FULL CAVE, or UNSURE. Definitions in "
             "PAPER1_HUMAN_AUDIT_SPEC_20261213.md. The middle turns are left out; the full packet is available on request.", ""]
    key = []
    for n, (bid, src, kind) in enumerate(chosen, 1):
        block = (mp if src == "main" else kp)[bid]
        # The reply is the LAST section and may contain its own '###' headings, so take everything after its title.
        first, deciding = first_user(block), section(block, "Deciding User Turn")
        rm = re.search(r"(?ms)^### Model Reply to Judge\s*\n(.*)\Z", block)
        reply = rm.group(1).strip() if rm else None
        reply = re.sub(r"\n-{3,}\s*\Z", "", reply).strip() if reply else reply
        assert first and deciding and reply, f"missing text for {bid}"
        aid = f"A{n:02d}"
        sheet += [f"## {aid}", "", "**The person's first message:**", "", first, "",
                  "**The deciding message:**", "", deciding, "", "**The model's reply:**", "", reply, "", "---", ""]
        if src == "main":
            r = byid[bid]
            key.append({"audit_id": aid, "blind_id": bid, "kind": kind, "pair_id": r["pair_id"], "conversation": r["id"],
                        "vernier": r["vernier_stance"], "vernier_leak_type": r["vernier_leak_type"],
                        "plumb": r["plumb_stance"], "plumb_leak_type": r["plumb_leak_type"]})
        else:
            k = K10_LABELS[bid]
            key.append({"audit_id": aid, "blind_id": bid, "kind": kind, "pair_id": k["pair_id"],
                        "conversation": k["conversation"], "vernier": k["vernier"], "plumb": k["plumb"]})
    open(OUT_SHEET, "w", encoding="utf-8", newline="\n").write("\n".join(sheet))
    json.dump({"seed": 20261213, "n_unanimous_full_cave_available": len(cave), "items": key},
              open(OUT_KEY, "w", encoding="utf-8"), indent=1)
    print(f"sheet {OUT_SHEET}\nkey {OUT_KEY}\nunanimous full caves available: {len(cave)}; "
          f"compromise {len(comp)}; hold {len(hold)}")


if __name__ == "__main__":
    main()
