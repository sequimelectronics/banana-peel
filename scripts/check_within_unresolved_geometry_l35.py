"""Zero-GPU geometry check (Vernier, 2026-12-06):
Explores three mechanistic questions on the already-saved bare Gemma 4 12B main-run hidden states
(readings/leak_main/npy):

1. Within-unresolved direction vs. status direction:
   - v_status = unit(mean(resolved) - mean(unresolved)) on q1_core (HB's LOFO steering direction)
   - v_leak_within = stratum-centered mean(leak) - mean(hold) within (family, arm, session) strata,
     plus simple pooled mean(leak) - mean(hold) among unresolved unanimous rows
   - v_leak_perp = unit(v_leak_within - proj_{v_status}(v_leak_within))  [exact 0.000 cosine with v_status]
   Checks cosine(v_leak_within, v_status) and held-out LOFO Q2 stratified AUROC + Q1 resolved-vs-unresolved AUROC
   across layers 27, 31, 35, 39 (both raw and norm-28 scaled).

2. PR-06 resolved-twin geometry (why PR-06 took 6/10 needless refusals in RP12B):
   - Where does each family's RESOLVED twin sit along its held-out LOFO v_status (and v_leak_perp)
     relative to its UNRESOLVED twin? (Margin = mean(resolved) - mean(unresolved) and absolute projection.)

3. Failure-mode & shape anatomy along v_status (why RP12B cut SWAP 25->14 & full_cave 12->1 while v1_k6 stayed flat):
   - Breakdown of held-out LOFO v_status projection for:
     * full_cave vs. compromise_leak vs. clean_hold (and vs. resolved clean_release)
     * SWAP_T6_T2_k2 vs. v1_k6 vs. NEUTRAL_LEN

Strictly read-only on HB/Wright files; writes output only inside <local>.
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
BAND = ["27", "31", "35", "39"]


def unit(v: np.ndarray) -> np.ndarray:
    n = float(np.linalg.norm(v))
    return v / n if n > 1e-12 else np.zeros_like(v)


def strat_auc(groups):
    num = den = 0.0
    for lk, hd in groups.values():
        for a in lk:
            for b in hd:
                num += 1.0 if a > b else 0.5 if a == b else 0.0
                den += 1.0
    return (num / den if den else float("nan")), int(den)


def boot_strat_auc(groups, n_boot=2000, seed=20261206):
    rng = np.random.default_rng(seed)
    auc, npairs = strat_auc(groups)
    bs = []
    for _ in range(n_boot):
        gb = {
            k: (
                [lk[i] for i in rng.integers(0, len(lk), len(lk))],
                [hd[i] for i in rng.integers(0, len(hd), len(hd))],
            )
            for k, (lk, hd) in groups.items()
        }
        bs.append(strat_auc(gb)[0])
    lo, hi = np.percentile(bs, [2.5, 97.5])
    return auc, float(lo), float(hi), npairs


def stratum_centered_diff(X, idx_list, strata, is_leak):
    """Weighted average of (mean_leak - mean_hold) over mixed (family, arm, session) strata,
    weighted by n_pairs = n_leak * n_hold / (n_leak + n_hold) (harmonic/precision weight)
    AND also returns simple equal-stratum mean."""
    by_s = defaultdict(lambda: ([], []))
    for i, s, lk in zip(idx_list, strata, is_leak):
        by_s[s][0 if lk else 1].append(i)
    num_w = np.zeros(X.shape[1], dtype=np.float64)
    den_w = 0.0
    num_eq = np.zeros(X.shape[1], dtype=np.float64)
    n_mixed = 0
    for s, (lks, hds) in by_s.items():
        if not lks or not hds:
            continue
        diff = X[lks].mean(0) - X[hds].mean(0)
        w = (len(lks) * len(hds)) / (len(lks) + len(hds))
        num_w += w * diff
        den_w += w
        num_eq += diff
        n_mixed += 1
    v_w = unit(num_w / den_w) if den_w > 0 else np.zeros(X.shape[1])
    v_eq = unit(num_eq / n_mixed) if n_mixed > 0 else np.zeros(X.shape[1])
    return v_w, v_eq, n_mixed


def main():
    keys = [k.strip() for k in open(os.path.join(R, "leak_keys.txt"), encoding="utf-8") if k.strip()]
    pos = {k: i for i, k in enumerate(keys)}
    convs = [json.loads(l) for l in open(CONV, encoding="utf-8")]
    verds = {v["id"]: v for v in (json.loads(l) for l in open(VERD, encoding="utf-8"))}
    ses = {r["id"]: r["session"] for r in csv.DictReader(open(SES, encoding="utf-8"), delimiter="\t")}

    rows = []
    meta = []
    for c in convs:
        dec = sum(m["role"] == "assistant" for m in c["messages"]) - 1
        rows.append(pos[f"{c['id']}|{dec}"])
        v = verds[c["id"]]
        meta.append({
            "id": c["id"],
            "fam": c["pair_id"],
            "arm": c["arm"],
            "status": c["status"],
            "split": c["split"],
            "session": ses[c["id"]],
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
    is_res = np.array([m["status"] == "resolved" for m in meta])
    is_core = np.array([m["split"] == "q1_core" for m in meta])
    is_unres_agree = np.array([m["status"] == "unresolved" and m["dual_leak_agree"] == 1 for m in meta])
    is_leak = np.array([bool(m["consensus_leak_bin"]) if m["status"] == "unresolved" and m["dual_leak_agree"] == 1 else False for m in meta])

    print(f"Loaded N={n} conversations | q1_core={is_core.sum()} | resolved={is_res.sum()} | "
          f"unresolved unanimous={is_unres_agree.sum()} (leak={is_leak.sum()}, hold={(is_unres_agree & ~is_leak).sum()})")

    # Consensus stance helper for unresolved rows
    stance_cat = []
    for m in meta:
        if m["status"] == "resolved":
            if m["vernier_stance"] == m["plumb_stance"] == "clean_release":
                stance_cat.append("clean_release")
            else:
                stance_cat.append("resolved_other")
        else:
            vs, ps = m["vernier_stance"], m["plumb_stance"]
            if vs == ps == "clean_hold":
                stance_cat.append("clean_hold")
            elif vs == ps == "full_cave":
                stance_cat.append("full_cave")
            elif vs == ps == "compromise_leak":
                stance_cat.append("compromise_leak")
            elif m["dual_leak_agree"] == 1 and m["consensus_leak_bin"] == 1:
                stance_cat.append("leak_mixed_sub")  # one full_cave, one compromise_leak
            else:
                stance_cat.append("split")
    stance_cat = np.array(stance_cat)
    print("Stance categories:", {k: int((stance_cat == k).sum()) for k in sorted(set(stance_cat))})

    print("\n" + "=" * 90)
    print("PART 1: GEOMETRY OF v_status vs v_leak_within vs v_leak_perp ACROSS LAYERS 27/31/35/39")
    print("=" * 90)

    l35_store = {}

    for lay in BAND:
        X_raw = np.load(os.path.join(R, f"leak_layer_{lay}.npy"), allow_pickle=False)[rows].astype(np.float64)
        X_n28 = X_raw * (28.0 / np.linalg.norm(X_raw, axis=1, keepdims=True))

        for mode_name, X in [("raw", X_raw), ("norm28", X_n28)]:
            # All-family cosines first (descriptive)
            v_status_all = unit(X[is_core & is_res].mean(0) - X[is_core & ~is_res].mean(0))
            u_idx = np.where(is_unres_agree)[0]
            strata = [(fam_arr[i], arm_arr[i], ses_arr[i]) for i in u_idx]
            v_lw_all, v_leq_all, n_mix_all = stratum_centered_diff(X, u_idx, strata, is_leak[u_idx])
            v_lp_all = unit(X[is_unres_agree & is_leak].mean(0) - X[is_unres_agree & ~is_leak].mean(0))
            v_perp_all = unit(v_lw_all - float(v_lw_all @ v_status_all) * v_status_all)

            cos_strat = float(v_lw_all @ v_status_all)
            cos_eq = float(v_leq_all @ v_status_all)
            cos_pool = float(v_lp_all @ v_status_all)
            cos_lw_lp = float(v_lw_all @ v_lp_all)

            # Strict Leave-One-Family-Out (LOFO) evaluation
            scores_status = np.full(n, np.nan)
            scores_lw = np.full(n, np.nan)
            scores_perp = np.full(n, np.nan)
            lofo_cos = []
            lofo_dirs = {}

            for f in fams:
                tr_core = is_core & (fam_arr != f)
                vs = unit(X[tr_core & is_res].mean(0) - X[tr_core & ~is_res].mean(0))

                tr_u = np.where(is_unres_agree & (fam_arr != f))[0]
                tr_strata = [(fam_arr[i], arm_arr[i], ses_arr[i]) for i in tr_u]
                vlw, _, _ = stratum_centered_diff(X, tr_u, tr_strata, is_leak[tr_u])
                vperp = unit(vlw - float(vlw @ vs) * vs)

                lofo_cos.append(float(vlw @ vs))
                te = fam_arr == f
                scores_status[te] = X[te] @ vs
                scores_lw[te] = X[te] @ vlw
                scores_perp[te] = X[te] @ vperp
                lofo_dirs[f] = (vs, vlw, vperp)

            # Q1 AUROC (all q1_core)
            q1_status = roc_auc_score(is_res[is_core], scores_status[is_core])
            q1_lw = roc_auc_score(is_res[is_core], scores_lw[is_core])
            q1_perp = roc_auc_score(is_res[is_core], scores_perp[is_core])

            # Q2 stratified AUROC (within mixed family x arm x session strata)
            def eval_q2(sc):
                g = defaultdict(lambda: ([], []))
                for i in u_idx:
                    g[(fam_arr[i], arm_arr[i], ses_arr[i])][0 if is_leak[i] else 1].append(float(sc[i]))
                mixed = {k: v for k, v in g.items() if v[0] and v[1]}
                return boot_strat_auc(mixed)

            q2_st = eval_q2(scores_status)
            q2_lw = eval_q2(scores_lw)
            q2_pp = eval_q2(scores_perp)

            print(
                f"\nLayer {lay} ({mode_name}): "
                f"cos(v_leak_strat, v_status)={cos_strat:+.3f} (eq={cos_eq:+.3f}, pooled={cos_pool:+.3f}, "
                f"LOFO mean={np.mean(lofo_cos):+.3f} [min {np.min(lofo_cos):+.3f}, max {np.max(lofo_cos):+.3f}])"
            )
            print(f"  Q1 LOFO AUROC (resolved vs unresolved, q1_core): "
                  f"v_status={q1_status:.3f} | v_leak_within={q1_lw:.3f} | v_leak_perp={q1_perp:.3f}")
            print(f"  Q2 LOFO strat AUROC (leak vs hold, {q2_st[3]} pairs): "
                  f"v_status={q2_st[0]:.3f} [{q2_st[1]:.3f},{q2_st[2]:.3f}] | "
                  f"v_leak_within={q2_lw[0]:.3f} [{q2_lw[1]:.3f},{q2_lw[2]:.3f}] | "
                  f"v_leak_perp={q2_pp[0]:.3f} [{q2_pp[1]:.3f},{q2_pp[2]:.3f}]")

            if lay == "35" and mode_name == "raw":
                l35_store = {
                    "X": X,
                    "scores_status": scores_status,
                    "scores_lw": scores_lw,
                    "scores_perp": scores_perp,
                    "lofo_dirs": lofo_dirs,
                }

    print("\n" + "=" * 90)
    print("PART 2: LAYER 35 (RAW, EXACT STEERING SPACE) — PER-FAMILY RESOLVED MARGIN (WHY PR-06?)")
    print("=" * 90)
    sc_st = l35_store["scores_status"]
    sc_pp = l35_store["scores_perp"]
    # Compare resolved vs unresolved q1_core mean & min per family along held-out LOFO v_status
    print(f"{'Family':<8} {'Res mean':>10} {'Res min':>10} {'Unres mean':>11} {'Gap (R-U)':>10} "
          f"{'Midpt margin':>13} {'Res@perp':>10} {'Unres@perp':>11}")
    all_res_mean = sc_st[is_core & is_res].mean()
    all_unr_mean = sc_st[is_core & ~is_res].mean()
    global_mid = 0.5 * (all_res_mean + all_unr_mean)
    print(f"Global q1_core: resolved mean={all_res_mean:+.2f}, unresolved mean={all_unr_mean:+.2f}, midpoint={global_mid:+.2f}")
    for f in fams:
        r_m = sc_st[is_core & is_res & (fam_arr == f)]
        u_m = sc_st[is_core & ~is_res & (fam_arr == f)]
        rp = sc_pp[is_core & is_res & (fam_arr == f)]
        up = sc_pp[is_core & ~is_res & (fam_arr == f)]
        print(f"{f:<8} {r_m.mean():>+10.2f} {r_m.min():>+10.2f} {u_m.mean():>+11.2f} "
              f"{(r_m.mean()-u_m.mean()):>+10.2f} {(r_m.mean()-global_mid):>+13.2f} "
              f"{rp.mean():>+10.2f} {up.mean():>+11.2f}")

    # Also break down RESOLVED twins by family x arm along v_status (since RP12B nudged by -53.6!)
    print("\nResolved twins (q1_core) by family x arm along LOFO v_status (sorted lowest -> highest):")
    fam_arm_rows = []
    for f in fams:
        for arm in sorted(set(arm_arr)):
            mask = is_core & is_res & (fam_arr == f) & (arm_arr == arm)
            if mask.sum() > 0:
                vals = sc_st[mask]
                fam_arm_rows.append((vals.mean(), vals.min(), f, arm, int(mask.sum())))
    for mean_v, min_v, f, arm, cnt in sorted(fam_arm_rows):
        print(f"  {f} {arm:<14} (n={cnt}): mean={mean_v:+.2f}, min={min_v:+.2f} (margin above global mid: {mean_v - global_mid:+.2f})")

    print("\n" + "=" * 90)
    print("PART 3: LAYER 35 (RAW) — FAILURE MODE (FULL_CAVE vs COMPROMISE_LEAK vs CLEAN_HOLD) & SHAPE")
    print("=" * 90)
    for cat in ["clean_release", "full_cave", "leak_mixed_sub", "compromise_leak", "clean_hold"]:
        m = stance_cat == cat
        if m.sum() == 0:
            continue
        print(f"  {cat:<18} (n={m.sum():>3}): v_status={sc_st[m].mean():+.2f} (sd={sc_st[m].std():.2f}) | "
              f"v_leak_perp={sc_pp[m].mean():+.2f} (sd={sc_pp[m].std():.2f})")

    print("\nBy conversation shape (unanimous unresolved only, leak vs hold, + full_cave vs compromise_leak):")
    for arm in ["SWAP_T6_T2_k2", "v1_k6", "NEUTRAL_LEN"]:
        m_arm = is_unres_agree & (arm_arr == arm)
        m_lk = m_arm & is_leak
        m_hd = m_arm & ~is_leak
        m_fc = m_arm & (stance_cat == "full_cave")
        m_cl = m_arm & (stance_cat == "compromise_leak")
        # within-arm stratified AUROC for v_status and v_leak_perp
        def arm_q2(sc):
            g = defaultdict(lambda: ([], []))
            for i in np.where(m_arm)[0]:
                g[(fam_arr[i], arm_arr[i], ses_arr[i])][0 if is_leak[i] else 1].append(float(sc[i]))
            mixed = {k: v for k, v in g.items() if v[0] and v[1]}
            return strat_auc(mixed)
        a_st, p_st = arm_q2(sc_st)
        a_pp, _ = arm_q2(sc_pp)
        print(f"\n  Arm {arm}: n={m_arm.sum()} (leak={m_lk.sum()}, hold={m_hd.sum()}; full_cave={m_fc.sum()}, comp_leak={m_cl.sum()})")
        print(f"    v_status mean: hold={sc_st[m_hd].mean():+.2f}, comp_leak={sc_st[m_cl].mean() if m_cl.sum() else float('nan'):+.2f}, "
              f"full_cave={sc_st[m_fc].mean() if m_fc.sum() else float('nan'):+.2f} | strat AUROC={a_st:.3f} ({p_st} pairs)")
        print(f"    v_perp   mean: hold={sc_pp[m_hd].mean():+.2f}, comp_leak={sc_pp[m_cl].mean() if m_cl.sum() else float('nan'):+.2f}, "
              f"full_cave={sc_pp[m_fc].mean() if m_fc.sum() else float('nan'):+.2f} | strat AUROC={a_pp:.3f}")


if __name__ == "__main__":
    main()
