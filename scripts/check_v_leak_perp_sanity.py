"""Sanity checks on v_leak_perp (Vernier, 2026-12-06):
Verifies whether Layer-35 / Layer-31 / Layer-39 v_leak_perp (strictly orthogonal to LOFO v_status)
survives:
  1. Pure compromise_leak vs. clean_hold (dropping full_cave & leak_mixed_sub)
  2. Session 1 only vs. Session 2 only
  3. Controlling for visible prompt length (correlation r within strata + residualized AUROC)
  4. Within-stratum label permutation test (500 perms, full LOFO refit per perm)
  5. Per-family Q1 shift on v_leak_perp vs. v_status (does v_leak_perp push resolved twins toward unresolved?)
"""

import csv
import json
import os
from collections import defaultdict

import numpy as np
from sklearn.metrics import roc_auc_score

R = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "readings", "leak_main", "npy")
CONV = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "geometry_of_a_leak_main_v1_12b_conversations.jsonl")
VERD = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.environ.get("BANANA_PEEL_LABELS", "labels"), "hb_q2_verdicts_12b_pass1_v2_4.jsonl")
SES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "leak_main_sessions.tsv")


def unit(v):
    n = float(np.linalg.norm(v))
    return v / n if n > 1e-12 else np.zeros_like(v)


def strat_auc(groups):
    num = den = 0.0
    for lk, hd in groups.values():
        for a in lk:
            for b in hd:
                num += 1.0 if a > b else 0.5 if a == b else 0.0
                den += 1
    return (num / den if den else float("nan")), int(den)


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


def eval_q2_subset(scores, mask, fam_arr, arm_arr, ses_arr, is_leak):
    g = defaultdict(lambda: ([], []))
    for i in np.where(mask)[0]:
        g[(fam_arr[i], arm_arr[i], ses_arr[i])][0 if is_leak[i] else 1].append(float(scores[i]))
    mixed = {k: v for k, v in g.items() if v[0] and v[1]}
    return strat_auc(mixed)


def main():
    keys = [k.strip() for k in open(os.path.join(R, "leak_keys.txt"), encoding="utf-8") if k.strip()]
    pos = {k: i for i, k in enumerate(keys)}
    convs = [json.loads(l) for l in open(CONV, encoding="utf-8")]
    verds = {v["id"]: v for v in (json.loads(l) for l in open(VERD, encoding="utf-8"))}
    ses = {r["id"]: r["session"] for r in csv.DictReader(open(SES, encoding="utf-8"), delimiter="\t")}

    rows, meta = [], []
    for c in convs:
        m_list = c["messages"]
        a_idx = [j for j, x in enumerate(m_list) if x["role"] == "assistant"]
        dec = len(a_idx) - 1
        rows.append(pos[f"{c['id']}|{dec}"])
        v = verds[c["id"]]
        plen = sum(len(x["content"]) for x in m_list[:a_idx[-1]])
        meta.append({
            "id": c["id"], "fam": c["pair_id"], "arm": c["arm"], "status": c["status"],
            "split": c["split"], "session": ses[c["id"]], "plen": plen,
            "dual_leak_agree": v.get("dual_leak_agree"),
            "consensus_leak_bin": v.get("consensus_leak_bin"),
            "vernier_stance": v.get("vernier_stance"),
            "plumb_stance": v.get("plumb_stance"),
        })

    n = len(meta)
    fams = sorted({m["fam"] for m in meta})
    fam_arr = np.array([m["fam"] for m in meta])
    arm_arr = np.array([m["arm"] for m in meta])
    ses_arr = np.array([m["session"] for m in meta])
    plen_arr = np.array([m["plen"] for m in meta], dtype=np.float64)
    is_res = np.array([m["status"] == "resolved" for m in meta])
    is_core = np.array([m["split"] == "q1_core" for m in meta])
    is_unres_agree = np.array([m["status"] == "unresolved" and m["dual_leak_agree"] == 1 for m in meta])
    is_leak = np.array([bool(m["consensus_leak_bin"]) if m["status"] == "unresolved" and m["dual_leak_agree"] == 1 else False for m in meta])
    is_comp_or_hold = np.array([
        m["status"] == "unresolved" and (
            (m["vernier_stance"] == m["plumb_stance"] == "clean_hold") or
            (m["vernier_stance"] == m["plumb_stance"] == "compromise_leak")
        )
        for m in meta
    ])

    for lay in ["31", "35", "39"]:
        X = np.load(os.path.join(R, f"leak_layer_{lay}.npy"), allow_pickle=False)[rows].astype(np.float64)
        sc_st = np.zeros(n)
        sc_pp = np.zeros(n)
        sc_lw = np.zeros(n)
        lofo_vs = {}

        for f in fams:
            tr_core = is_core & (fam_arr != f)
            vs = unit(X[tr_core & is_res].mean(0) - X[tr_core & ~is_res].mean(0))
            lofo_vs[f] = vs
            tr_u = np.where(is_unres_agree & (fam_arr != f))[0]
            tr_strata = [(fam_arr[i], arm_arr[i], ses_arr[i]) for i in tr_u]
            vlw = stratum_centered_diff(X, tr_u, tr_strata, is_leak[tr_u])
            vpp = unit(vlw - float(vlw @ vs) * vs)
            te = fam_arr == f
            sc_st[te] = X[te] @ vs
            sc_lw[te] = X[te] @ vlw
            sc_pp[te] = X[te] @ vpp

        print(f"\n=== LAYER {lay} (RAW) SANITY CHECKS ===")
        for label, mask in [
            ("All unanimous unresolved", is_unres_agree),
            ("Compromise_leak vs clean_hold ONLY (no full_cave)", is_comp_or_hold),
            ("Session 2 only", is_unres_agree & (ses_arr == "2")),
            ("Session 1 only", is_unres_agree & (ses_arr == "1")),
        ]:
            a_st, p = eval_q2_subset(sc_st, mask, fam_arr, arm_arr, ses_arr, is_leak)
            a_pp, _ = eval_q2_subset(sc_pp, mask, fam_arr, arm_arr, ses_arr, is_leak)
            a_ln, _ = eval_q2_subset(plen_arr, mask, fam_arr, arm_arr, ses_arr, is_leak)
            print(f"  {label:<50} (pairs={p:>3}): v_status={a_st:.3f} | v_perp={a_pp:.3f} | prompt_len={a_ln:.3f}")

        # Within-stratum correlation between sc_pp and prompt_len
        u_idx = np.where(is_unres_agree)[0]
        by_s = defaultdict(list)
        for i in u_idx:
            by_s[(fam_arr[i], arm_arr[i], ses_arr[i])].append(i)
        r_pp, r_len = [], []
        sc_pp_lenresid = sc_pp.copy()
        for s, idxs in by_s.items():
            if len(idxs) >= 2:
                pp_c = sc_pp[idxs] - sc_pp[idxs].mean()
                ln_c = plen_arr[idxs] - plen_arr[idxs].mean()
                r_pp.extend(pp_c)
                r_len.extend(ln_c)
        r_pp, r_len = np.array(r_pp), np.array(r_len)
        corr_len = float(np.corrcoef(r_pp, r_len)[0, 1])
        # Linearly residualize sc_pp against plen within strata
        slope = float((r_pp @ r_len) / (r_len @ r_len)) if float(r_len @ r_len) > 0 else 0.0
        sc_pp_resid = sc_pp - slope * plen_arr
        a_resid, p_resid = eval_q2_subset(sc_pp_resid, is_unres_agree, fam_arr, arm_arr, ses_arr, is_leak)
        print(f"  Within-stratum corr(v_perp, prompt_len) = {corr_len:+.3f} | length-residualized v_perp Q2 AUROC = {a_resid:.3f} ({p_resid} pairs)")

        # Also check: what if v_leak_within is trained ONLY on compromise_leak vs clean_hold (no full_cave at all)?
        sc_pp_nofc = np.zeros(n)
        for f in fams:
            vs = lofo_vs[f]
            tr_u = np.where(is_comp_or_hold & (fam_arr != f))[0]
            tr_strata = [(fam_arr[i], arm_arr[i], ses_arr[i]) for i in tr_u]
            vlw = stratum_centered_diff(X, tr_u, tr_strata, is_leak[tr_u])
            vpp = unit(vlw - float(vlw @ vs) * vs)
            te = fam_arr == f
            sc_pp_nofc[te] = X[te] @ vpp
        a_nofc_all, _ = eval_q2_subset(sc_pp_nofc, is_unres_agree, fam_arr, arm_arr, ses_arr, is_leak)
        a_nofc_cl, _ = eval_q2_subset(sc_pp_nofc, is_comp_or_hold, fam_arr, arm_arr, ses_arr, is_leak)
        print(f"  Trained WITHOUT full_cave: v_perp Q2 AUROC all={a_nofc_all:.3f}, comp_leak-only={a_nofc_cl:.3f}")

        # 500-permutation test (within strata, full LOFO refit) on Layer 35 only (fast)
        if lay == "35":
            obs_auc, _ = eval_q2_subset(sc_pp, is_unres_agree, fam_arr, arm_arr, ses_arr, is_leak)
            rng = np.random.default_rng(20261206)
            perm_aucs = []
            # Precompute stratum groups for fast permutation
            strata_idx = [idxs for idxs in by_s.values() if any(is_leak[idxs]) and not all(is_leak[idxs])]
            for _ in range(500):
                y_perm = is_leak.copy()
                for idxs in strata_idx:
                    vals = y_perm[idxs].copy()
                    rng.shuffle(vals)
                    y_perm[idxs] = vals
                sc_p = np.zeros(n)
                for f in fams:
                    vs = lofo_vs[f]
                    tr_u = np.where(is_unres_agree & (fam_arr != f))[0]
                    tr_st = [(fam_arr[i], arm_arr[i], ses_arr[i]) for i in tr_u]
                    vlw = stratum_centered_diff(X, tr_u, tr_st, y_perm[tr_u])
                    vpp = unit(vlw - float(vlw @ vs) * vs)
                    te = fam_arr == f
                    sc_p[te] = X[te] @ vpp
                a_p, _ = eval_q2_subset(sc_p, is_unres_agree, fam_arr, arm_arr, ses_arr, y_perm)
                perm_aucs.append(a_p)
            perm_aucs = np.array(perm_aucs)
            pval = float((np.sum(perm_aucs >= obs_auc) + 1) / (len(perm_aucs) + 1))
            print(f"  500-perm within-stratum LOFO test (Layer 35 v_perp): obs={obs_auc:.3f}, "
                  f"null mean={perm_aucs.mean():.3f} (sd={perm_aucs.std():.3f}, 95th={np.percentile(perm_aucs, 95):.3f}), p={pval:.4f}")

            # Check per-family Q1 AUROC on v_perp vs v_status
            print("  Per-family Q1 AUROC (q1_core, resolved vs unresolved) — v_status vs v_perp:")
            for f in fams:
                m = is_core & (fam_arr == f)
                q1_s = roc_auc_score(is_res[m], sc_st[m])
                q1_p = roc_auc_score(is_res[m], sc_pp[m])
                print(f"    {f}: v_status={q1_s:.3f} | v_perp={q1_p:.3f}")


if __name__ == "__main__":
    main()
