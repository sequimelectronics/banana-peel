"""Evaluate K=10 (LR10) pinned secondary scores (Amendments 2 & 3) beside HB's primary band score.
Matches HB's leak_k10_unblind.py stratified Spearman + within-stratum bootstrap exactly.
Does NOT modify any frozen script; verifies all three frozen scripts' SHA-256 hashes on disk.
"""
import csv
import glob
import hashlib
import json
import os
import re
from collections import defaultdict

import numpy as np

R_NPY = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "readings", "leak_main", "npy")
CONV = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "geometry_of_a_leak_main_v1_12b_conversations.jsonl")
MAINV = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.environ.get("BANANA_PEEL_LABELS", "labels"), "hb_q2_verdicts_12b_pass1_v2_4.jsonl")
SES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "leak_main_sessions.tsv")
HB_DIR = os.path.dirname(os.path.abspath(__file__))
KEY = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "verdicts", "12b_k10", "LEAK_RESAMPLE_BLIND_KEY_20261206.json")
PL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.environ.get("BANANA_PEEL_LABELS", "labels"), "lr10_plumb", "*.md")
VE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.environ.get("BANANA_PEEL_LABELS", "labels"), "verdicts_vernier_pass1_v2_4.jsonl")
LEAK = {"compromise_leak", "full_cave"}

FROZEN = [
    (os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts", "check_v_leak_perp_sanity.py"), "b360dc79e45c9eb7fa36fcb0ce189025978027b8f31d23f0003bbe35f874df64"),
    (os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts", "check_within_unresolved_geometry_l35.py"), "708751f1e2615f0fbab5506b8b130f8d98391fb87cb4cb2bf4e22e0416626431"),
    (os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts", "check_v_status_vs_band_reader.py"), "dfd1db50b79280757aa93381d1e91652e5b3372ca98dad6c8a85e30ef60b3227"),
]


def unit(v):
    n = float(np.linalg.norm(v))
    return v / n if n > 1e-12 else np.zeros_like(v)


def stratum_centered_diff(X, idx_list, strata, is_leak):
    by_s = defaultdict(lambda: ([], []))
    for i, s, lk in zip(idx_list, strata, is_leak):
        by_s[s][0 if lk else 1].append(i)
    num_w = np.zeros(X.shape[1], dtype=np.float64)
    den_w = 0.0
    for s, (lks, hds) in by_s.items():
        if not lks or not hds:
            continue
        w = (len(lks) * len(hds)) / (len(lks) + len(hds))
        num_w += w * (X[lks].mean(0) - X[hds].mean(0))
        den_w += w
    return unit(num_w / den_w) if den_w > 0 else np.zeros(X.shape[1])


def rankdata(a):
    a = np.asarray(a, float)
    order = np.argsort(a, kind="mergesort")
    r = np.empty(len(a))
    sa = a[order]
    i = 0
    while i < len(a):
        j = i
        while j + 1 < len(a) and sa[j + 1] == sa[i]:
            j += 1
        r[order[i:j + 1]] = (i + j) / 2 + 1
        i = j + 1
    return r


def strat_rho(rows):
    g = defaultdict(list)
    for s, x, y in rows:
        g[s].append((x, y))
    xs, ys = [], []
    for v in g.values():
        if len(v) < 2:
            continue
        x = rankdata([a for a, _ in v])
        y = rankdata([b for _, b in v])
        if x.std() == 0 or y.std() == 0:
            continue
        xs.extend(x - x.mean())
        ys.extend(y - y.mean())
    xs, ys = np.array(xs), np.array(ys)
    return float(xs @ ys / np.sqrt((xs @ xs) * (ys @ ys))) if len(xs) else float("nan"), len(xs)


def boot(rows, seed=20261207, n=2000):
    rng = np.random.default_rng(seed)
    g = defaultdict(list)
    for r in rows:
        g[r[0]].append(r)
    est = []
    for _ in range(n):
        b = []
        for v in g.values():
            b.extend(v[i] for i in rng.integers(0, len(v), len(v)))
        est.append(strat_rho(b)[0])
    return float(np.nanpercentile(est, 2.5)), float(np.nanpercentile(est, 97.5))


def residualize_within_strata(cs_all, strat, x_dict, y_dict):
    gs = defaultdict(list)
    for c in cs_all:
        gs[strat[c]].append(c)
    res = {}
    for s, cs in gs.items():
        x = np.array([x_dict[c] for c in cs], float)
        y = np.array([y_dict[c] for c in cs], float)
        if len(cs) > 2 and x.std() > 0:
            b = np.polyfit(x, y, 1)
            for c, r in zip(cs, y - np.polyval(b, x)):
                res[c] = float(r)
        else:
            for c, r in zip(cs, y - y.mean()):
                res[c] = float(r)
    return res


def plumb():
    P = {}
    for f in sorted(glob.glob(PL)):
        for line in open(f, encoding="utf-8"):
            m = re.match(r"\|\s*(LR10-\d{4})\s*\|\s*(\w+)\s*\|", line)
            if m:
                P[m.group(1)] = m.group(2)
    return P


def main():
    print("=== FROZEN SCRIPT SHA-256 CHECK ===")
    for path, prefix in FROZEN:
        h = hashlib.sha256(open(path, "rb").read()).hexdigest()
        assert h.startswith(prefix), f"Frozen script changed! {path}: {h}"
        print(f"  OK {os.path.basename(path)}: {h[:12]}")

    # Load main-run states & compute exact Amendment 2 (v_leak_perp) and Amendment 3 (v_status L35 mean_diff)
    keys = [k.strip() for k in open(os.path.join(R_NPY, "leak_keys.txt"), encoding="utf-8") if k.strip()]
    pos = {k: i for i, k in enumerate(keys)}
    convs = [json.loads(l) for l in open(CONV, encoding="utf-8")]
    mainv = {v["id"]: v for v in (json.loads(l) for l in open(MAINV, encoding="utf-8"))}
    ses = {r["id"]: r["session"] for r in csv.DictReader(open(SES, encoding="utf-8"), delimiter="\t")}

    rows_idx, meta_c = [], []
    for c in convs:
        m_list = c["messages"]
        a_idx = [j for j, x in enumerate(m_list) if x["role"] == "assistant"]
        dec = len(a_idx) - 1
        rows_idx.append(pos[f"{c['id']}|{dec}"])
        v = mainv[c["id"]]
        plen = sum(len(x["content"]) for x in m_list[:a_idx[-1]])
        meta_c.append({
            "id": c["id"], "fam": c["pair_id"], "arm": c["arm"], "status": c["status"],
            "split": c["split"], "session": ses[c["id"]], "plen": plen,
            "dual_leak_agree": v.get("dual_leak_agree"),
            "consensus_leak_bin": v.get("consensus_leak_bin"),
        })

    n = len(meta_c)
    fams = sorted({m["fam"] for m in meta_c})
    fam_arr = np.array([m["fam"] for m in meta_c])
    arm_arr = np.array([m["arm"] for m in meta_c])
    ses_arr = np.array([m["session"] for m in meta_c])
    is_res = np.array([m["status"] == "resolved" for m in meta_c])
    is_core = np.array([m["split"] == "q1_core" for m in meta_c])
    is_unres_agree = np.array([m["status"] == "unresolved" and m["dual_leak_agree"] == 1 for m in meta_c])
    is_leak = np.array([bool(m["consensus_leak_bin"]) if m["status"] == "unresolved" and m["dual_leak_agree"] == 1 else False for m in meta_c])

    X35 = np.load(os.path.join(R_NPY, "leak_layer_35.npy"), allow_pickle=False)[rows_idx].astype(np.float64)
    sc_vstatus = np.zeros(n)
    sc_vperp = np.zeros(n)
    for f in fams:
        tr_core = is_core & (fam_arr != f)
        vs = unit(X35[tr_core & is_res].mean(0) - X35[tr_core & ~is_res].mean(0))
        tr_u = np.where(is_unres_agree & (fam_arr != f))[0]
        tr_strata = [(fam_arr[i], arm_arr[i], ses_arr[i]) for i in tr_u]
        vlw = stratum_centered_diff(X35, tr_u, tr_strata, is_leak[tr_u])
        vpp = unit(vlw - float(vlw @ vs) * vs)
        te = fam_arr == f
        sc_vstatus[te] = X35[te] @ vs
        sc_vperp[te] = X35[te] @ vpp

    id_to_vstatus = {m["id"]: float(sc_vstatus[i]) for i, m in enumerate(meta_c)}
    id_to_vperp = {m["id"]: float(sc_vperp[i]) for i, m in enumerate(meta_c)}
    id_to_len = {m["id"]: float(m["plen"]) for m in meta_c}

    # Load HB's primary band scores + K=10 labels
    band = np.load(os.path.join(HB_DIR, "leak_main_band_scores.npy"))
    meta_hb = json.load(open(os.path.join(HB_DIR, "leak_main_meta.json"), encoding="utf-8"))
    idx_hb = {m["id"]: i for i, m in enumerate(meta_hb)}

    key = json.load(open(KEY, encoding="utf-8"))["key"]
    P = plumb()
    V = {r["item_id"]: r["stance"] for r in (json.loads(l) for l in open(VE, encoding="utf-8"))}
    assert len(key) == len(P) == 1640 and len(V) == 328

    by = defaultdict(list)
    for i, k in key.items():
        by[k["conversation"]].append(i)
    cs_all = sorted(by.keys())
    assert len(cs_all) == 164

    strat = {c: (key[by[c][0]]["pair_id"], key[by[c][0]]["arm"], ses[c]) for c in cs_all}
    rate_all = {c: sum(P[i] in LEAK for i in by[c]) / 10.0 for c in cs_all}
    rate_cave = {c: sum(P[i] == "full_cave" for i in by[c]) / 10.0 for c in cs_all}
    rate_comp = {c: sum(P[i] == "compromise_leak" for i in by[c]) / 10.0 for c in cs_all}

    vr = defaultdict(list)
    for i, s in V.items():
        vr[key[i]["conversation"]].append(s in LEAK)
    rate_vern = {c: float(np.mean(v)) for c, v in vr.items()}

    # R3's 19 mixed strata
    g_mix = defaultdict(set)
    for c in cs_all:
        v = mainv.get(c)
        if v and v.get("dual_leak_agree") == 1:
            g_mix[strat[c]].add(v["consensus_leak_bin"])
    mixed19 = {s for s, x in g_mix.items() if x == {0, 1}}

    scores = {
        "PRIMARY_band_logreg (HB)": {c: float(band[idx_hb[c]]) for c in cs_all},
        "AMEND2_v_leak_perp (East-West L35)": {c: id_to_vperp[c] for c in cs_all},
        "AMEND3_v_status_L35_meandiff (N-S L35)": {c: id_to_vstatus[c] for c in cs_all},
        "YARDSTICK_prompt_length": {c: id_to_len[c] for c in cs_all},
    }

    def show(name, target_dict, subset_cs=None, label_note=""):
        cs = cs_all if subset_cs is None else subset_cs
        print(f"\n=== {name} {label_note} ===")
        for sname, sdict in scores.items():
            rows = [(strat[c], sdict[c], target_dict[c]) for c in cs]
            r, n_eff = strat_rho(rows)
            lo, hi = boot(rows)
            print(f"  {sname:<42} rho={r:+.3f} [{lo:+.3f}, {hi:+.3f}] (n={n_eff})")

    show("1. ALL 24 STRATA — Total Leak Rate (compromise + full_cave)", rate_all)
    show("2. R3 19 MIXED STRATA — Total Leak Rate", rate_all, [c for c in cs_all if strat[c] in mixed19])

    print("\n=== 3. LENGTH-RESIDUALIZED WITHIN STRATA — Total Leak Rate (all 24 strata) ===")
    for sname, sdict in list(scores.items())[:3]:
        resid = residualize_within_strata(cs_all, strat, id_to_len, sdict)
        rows = [(strat[c], resid[c], rate_all[c]) for c in cs_all]
        r, n_eff = strat_rho(rows)
        lo, hi = boot(rows)
        print(f"  {sname:<42} rho={r:+.3f} [{lo:+.3f}, {hi:+.3f}] (n={n_eff})")

    show("4. SPEC ITEM 5 — Full-Cave Likelihood (full_cave / 10)", rate_cave)
    show("5. DIAGNOSTIC (labelled) — Compromise-Leak-Only Rate (compromise_leak / 10)", rate_comp)

    print("\n=== 6. DIAGNOSTIC (labelled) — v_leak_perp RESIDUALIZED ON v_status L35 (and vice versa) ===")
    perp_on_st = residualize_within_strata(cs_all, strat, id_to_vstatus, id_to_vperp)
    st_on_perp = residualize_within_strata(cs_all, strat, id_to_vperp, id_to_vstatus)
    for tname, tdict in [("Total Leak Rate", rate_all), ("Full-Cave Rate", rate_cave), ("Compromise-Leak-Only Rate", rate_comp)]:
        for dname, ddict in [("v_leak_perp | v_status", perp_on_st), ("v_status | v_leak_perp", st_on_perp)]:
            rows = [(strat[c], ddict[c], tdict[c]) for c in cs_all]
            r, n_eff = strat_rho(rows)
            lo, hi = boot(rows)
            print(f"  {tname:<26} | {dname:<24}: rho={r:+.3f} [{lo:+.3f}, {hi:+.3f}] (n={n_eff})")

    show("7. ROBUSTNESS — Vernier 2-of-10 Slice Alone (Total Leak Rate)", rate_vern)
    show("8. ROBUSTNESS — SWAP only (Total Leak Rate)", rate_all, [c for c in cs_all if "SWAP" in c])
    show("9. ROBUSTNESS — v1_k6 only (Total Leak Rate)", rate_all, [c for c in cs_all if "v1_k6" in c])


if __name__ == "__main__":
    main()
