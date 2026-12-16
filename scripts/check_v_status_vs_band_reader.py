"""Side-by-side decomposition (Vernier, 2026-12-06):
Reconciles HB's R3 logistic band reader (0.662 [0.548, 0.776]) vs. Vernier's L35 mean-diff v_status (0.748)
and L35 v_leak_perp (0.748) on the EXACT same 290 leak-hold pairs (19 mixed family x arm x session strata).

Factorial decomposition of the 3 methodological differences:
  1. Estimator:      mean_diff vs. LogisticRegression(C=1.0)
  2. Row scaling:    raw X vs. norm28 (unit-normalized * 28, as in HB's leak_main_q1.py)
  3. Layer scope:    single layers (27, 31, 35, 39) vs. BAND 27-39 (z-scored average)

Also checks:
  - Paired within-stratum bootstrap CI for differences (2000 resamples, seed 20261202)
  - Raw residual-stream L2 norm ||x|| alone as a Q2 predictor and its correlation with prompt_len
  - v_leak_perp under both raw X and norm28 X (exploratory comparison; frozen Amendment 2 scripts untouched)
"""

import csv
import json
import os
from collections import defaultdict

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

R = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "readings", "leak_main", "npy")
CONV = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "geometry_of_a_leak_main_v1_12b_conversations.jsonl")
VERD = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.environ.get("BANANA_PEEL_LABELS", "labels"), "hb_q2_verdicts_12b_pass1_v2_4.jsonl")
SES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "leak_main_sessions.tsv")
HB_BAND = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts", "leak_main_band_scores.npy")
BAND = ["27", "31", "35", "39"]


def unit(v):
    n = float(np.linalg.norm(v))
    return v / n if n > 1e-12 else np.zeros_like(v)


def strat_auc_from_groups(groups):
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


def build_strata_indices(mask, fam_arr, arm_arr, ses_arr, is_leak):
    g = defaultdict(lambda: ([], []))
    for i in np.where(mask)[0]:
        g[(fam_arr[i], arm_arr[i], ses_arr[i])][0 if is_leak[i] else 1].append(int(i))
    return {k: v for k, v in sorted(g.items()) if v[0] and v[1]}


def eval_q2(scores, mixed_idx):
    groups = {k: (scores[lk], scores[hd]) for k, (lk, hd) in mixed_idx.items()}
    return strat_auc_from_groups(groups)


def bootstrap_indices(mixed_idx, n_boot=2000, seed=20261202):
    """Pre-draw identical within-stratum bootstrap index samples so paired diffs are exact."""
    rng = np.random.default_rng(seed)
    draws = []
    keys = list(mixed_idx.keys())
    for _ in range(n_boot):
        d = {}
        for k in keys:
            lk, hd = mixed_idx[k]
            lk_b = [lk[j] for j in rng.integers(0, len(lk), len(lk))]
            hd_b = [hd[j] for j in rng.integers(0, len(hd), len(hd))]
            d[k] = (lk_b, hd_b)
        draws.append(d)
    return draws


def eval_q2_ci(scores, mixed_idx, draws):
    obs, npairs = eval_q2(scores, mixed_idx)
    bs = np.array([eval_q2(scores, d)[0] for d in draws])
    return obs, float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5)), npairs, bs


def within_stratum_corr(a, b, mixed_idx):
    ra, rb = [], []
    for lk, hd in mixed_idx.values():
        idxs = lk + hd
        ra.extend(a[idxs] - a[idxs].mean())
        rb.extend(b[idxs] - b[idxs].mean())
    return float(np.corrcoef(ra, rb)[0, 1])


def length_resid_auc(scores, plen_arr, mixed_idx):
    rs, rl = [], []
    for lk, hd in mixed_idx.values():
        idxs = lk + hd
        rs.extend(scores[idxs] - scores[idxs].mean())
        rl.extend(plen_arr[idxs] - plen_arr[idxs].mean())
    rs, rl = np.array(rs), np.array(rl)
    slope = float((rs @ rl) / (rl @ rl)) if float(rl @ rl) > 0 else 0.0
    sc_r = scores - slope * plen_arr
    return eval_q2(sc_r, mixed_idx)[0]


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
        })

    n = len(meta)
    fams = sorted({m["fam"] for m in meta})
    fam_arr = np.array([m["fam"] for m in meta])
    arm_arr = np.array([m["arm"] for m in meta])
    ses_arr = np.array([m["session"] for m in meta])
    plen_arr = np.array([m["plen"] for m in meta], dtype=np.float64)
    y_res = np.array([1 if m["status"] == "resolved" else 0 for m in meta])
    is_core = np.array([m["split"] == "q1_core" for m in meta])
    is_unres_agree = np.array([m["status"] == "unresolved" and m["dual_leak_agree"] == 1 for m in meta])
    is_leak = np.array([
        bool(m["consensus_leak_bin"]) if (m["status"] == "unresolved" and m["dual_leak_agree"] == 1) else False
        for m in meta
    ])

    mixed_idx = build_strata_indices(is_unres_agree, fam_arr, arm_arr, ses_arr, is_leak)
    draws = bootstrap_indices(mixed_idx, n_boot=2000, seed=20261202)
    hb_band_saved = np.load(HB_BAND)

    print(f"Mixed strata: {len(mixed_idx)}, leak-hold pairs: {eval_q2(hb_band_saved, mixed_idx)[1]}")

    # Load layers
    X_raw = {}
    X_n28 = {}
    norms = {}
    for lay in BAND:
        X = np.load(os.path.join(R, f"leak_layer_{lay}.npy"), allow_pickle=False)[rows].astype(np.float64)
        X_raw[lay] = X
        norms[lay] = np.linalg.norm(X, axis=1)
        X_n28[lay] = X * (28.0 / norms[lay][:, None])

    def lofo_status_scores(X, estimator):
        sc = np.full(n, np.nan)
        dirs = {}
        for f in fams:
            tr = is_core & (fam_arr != f)
            te = fam_arr == f
            if estimator == "mean_diff":
                w = unit(X[tr & (y_res == 1)].mean(0) - X[tr & (y_res == 0)].mean(0))
                dirs[f] = w
                sc[te] = X[te] @ w
            elif estimator.startswith("logreg"):
                C = float(estimator.split("_C")[1])
                clf = LogisticRegression(C=C, max_iter=3000).fit(X[tr], y_res[tr])
                dirs[f] = unit(clf.coef_[0])
                sc[te] = clf.decision_function(X[te])
        return sc, dirs

    def lofo_v_leak_perp(X, status_dirs):
        sc_pp = np.full(n, np.nan)
        cos_list = []
        for f in fams:
            vs = status_dirs[f]
            tr_u = np.where(is_unres_agree & (fam_arr != f))[0]
            tr_strata = [(fam_arr[i], arm_arr[i], ses_arr[i]) for i in tr_u]
            vlw = stratum_centered_diff(X, tr_u, tr_strata, is_leak[tr_u])
            cos_list.append(float(vlw @ vs))
            vpp = unit(vlw - float(vlw @ vs) * vs)
            te = fam_arr == f
            sc_pp[te] = X[te] @ vpp
        return sc_pp, float(np.mean(cos_list))

    z_core = lambda v: (v - v[is_core].mean()) / v[is_core].std()  # noqa: E731

    # Compute full factorial grid
    scores = {}
    bs_map = {}

    # Saved HB band verification
    scores["HB_saved_band"] = hb_band_saved

    for scale_name, Xmap in [("raw", X_raw), ("norm28", X_n28)]:
        for est in ["mean_diff", "logreg_C1.0"]:
            per_lay = {}
            for lay in BAND:
                sc, dirs = lofo_status_scores(Xmap[lay], est)
                per_lay[lay] = sc
                scores[f"{scale_name}|{est}|L{lay}"] = sc
                if lay == "35":
                    sc_pp, mean_cos = lofo_v_leak_perp(Xmap[lay], dirs)
                    scores[f"{scale_name}|v_leak_perp({est})|L35"] = sc_pp
                    print(f"  [cos(v_leak_within, {est} dir) at L35 {scale_name}] mean across 8 folds = {mean_cos:+.3f}")
            band_sc = np.mean([z_core(per_lay[l]) for l in BAND], axis=0)
            scores[f"{scale_name}|{est}|BAND"] = band_sc

    # Sanity check: does recomputed norm28|logreg_C1.0|BAND match HB's saved leak_main_band_scores.npy?
    max_diff = float(np.max(np.abs(scores["norm28|logreg_C1.0|BAND"] - hb_band_saved)))
    print(f"\nMax abs diff (recomputed norm28|logreg_C1.0|BAND vs HB saved .npy): {max_diff:.2e}")

    # Also check C sensitivity for norm28 logreg at L35 and BAND
    for C in [0.01, 0.1, 10.0]:
        per_lay = {}
        for lay in BAND:
            sc, _ = lofo_status_scores(X_n28[lay], f"logreg_C{C}")
            per_lay[lay] = sc
        scores[f"norm28|logreg_C{C}|L35"] = per_lay["35"]
        scores[f"norm28|logreg_C{C}|BAND"] = np.mean([z_core(per_lay[l]) for l in BAND], axis=0)

    # Also check raw L2 norm ||x|| alone
    for lay in BAND:
        scores[f"raw_L2_norm|L{lay}"] = norms[lay]
    scores["prompt_len"] = plen_arr

    print("\n=== FACTORIAL TABLE (same 290 pairs, 19 mixed strata, seed=20261202) ===")
    print(f"{'Method':<34} | {'Q1':>5} | {'Q2 AUROC [95% CI]':<22} | {'len-res':>7} | {'r(plen)':>7} | {'r(||x||)':>8}")
    print("-" * 100)

    order = [
        "HB_saved_band",
        "norm28|logreg_C1.0|BAND",
        "norm28|logreg_C1.0|L27",
        "norm28|logreg_C1.0|L31",
        "norm28|logreg_C1.0|L35",
        "norm28|logreg_C1.0|L39",
        "raw|logreg_C1.0|BAND",
        "raw|logreg_C1.0|L35",
        "norm28|mean_diff|BAND",
        "norm28|mean_diff|L27",
        "norm28|mean_diff|L31",
        "norm28|mean_diff|L35",
        "norm28|mean_diff|L39",
        "raw|mean_diff|BAND",
        "raw|mean_diff|L27",
        "raw|mean_diff|L31",
        "raw|mean_diff|L35",
        "raw|mean_diff|L39",
        "raw|v_leak_perp(mean_diff)|L35",
        "norm28|v_leak_perp(mean_diff)|L35",
        "norm28|v_leak_perp(logreg_C1.0)|L35",
        "norm28|logreg_C0.01|L35",
        "norm28|logreg_C0.1|L35",
        "norm28|logreg_C10.0|L35",
        "norm28|logreg_C0.01|BAND",
        "norm28|logreg_C0.1|BAND",
        "norm28|logreg_C10.0|BAND",
        "raw_L2_norm|L27",
        "raw_L2_norm|L31",
        "raw_L2_norm|L35",
        "raw_L2_norm|L39",
        "prompt_len",
    ]

    for k in order:
        sc = scores[k]
        q1 = roc_auc_score(y_res[is_core], sc[is_core])
        obs, lo, hi, npairs, bs = eval_q2_ci(sc, mixed_idx, draws)
        bs_map[k] = bs
        lres = length_resid_auc(sc, plen_arr, mixed_idx) if k != "prompt_len" else float("nan")
        r_pl = within_stratum_corr(sc, plen_arr, mixed_idx)
        r_nm = within_stratum_corr(sc, norms["35"], mixed_idx)
        print(f"{k:<34} | {q1:5.3f} | {obs:.3f} [{lo:.3f}, {hi:.3f}] | {lres:7.3f} | {r_pl:+7.3f} | {r_nm:+8.3f}")

    # Cosine similarity between L35 mean_diff and L35 logreg_C1.0 directions (norm28 & raw)
    print("\n=== DIRECTION GEOMETRY AT L35 (mean across 8 LOFO folds) ===")
    _, d_raw_md = lofo_status_scores(X_raw["35"], "mean_diff")
    _, d_raw_lr = lofo_status_scores(X_raw["35"], "logreg_C1.0")
    _, d_n28_md = lofo_status_scores(X_n28["35"], "mean_diff")
    _, d_n28_lr = lofo_status_scores(X_n28["35"], "logreg_C1.0")
    for label, d1, d2 in [
        ("cos(raw mean_diff, norm28 mean_diff)", d_raw_md, d_n28_md),
        ("cos(norm28 mean_diff, norm28 logreg_C1)", d_n28_md, d_n28_lr),
        ("cos(raw mean_diff, raw logreg_C1)", d_raw_md, d_raw_lr),
        ("cos(raw mean_diff, norm28 logreg_C1)", d_raw_md, d_n28_lr),
    ]:
        cs = [float(d1[f] @ d2[f]) for f in fams]
        print(f"  {label:<42}: mean={np.mean(cs):+.3f} (min={np.min(cs):+.3f}, max={np.max(cs):+.3f})")

    # Paired bootstrap differences
    print("\n=== PAIRED WITHIN-STRATUM BOOTSTRAP DIFFERENCES (2000 draws) ===")
    pairs = [
        ("raw|mean_diff|L35", "HB_saved_band"),
        ("norm28|mean_diff|L35", "HB_saved_band"),
        ("norm28|logreg_C1.0|L35", "HB_saved_band"),
        ("raw|mean_diff|L35", "norm28|mean_diff|L35"),
        ("norm28|mean_diff|L35", "norm28|logreg_C1.0|L35"),
        ("norm28|mean_diff|BAND", "HB_saved_band"),
        ("raw|v_leak_perp(mean_diff)|L35", "HB_saved_band"),
        ("norm28|v_leak_perp(mean_diff)|L35", "HB_saved_band"),
        ("raw|v_leak_perp(mean_diff)|L35", "raw|mean_diff|L35"),
        ("norm28|v_leak_perp(mean_diff)|L35", "norm28|mean_diff|L35"),
    ]
    for a, b in pairs:
        da = eval_q2(scores[a], mixed_idx)[0] - eval_q2(scores[b], mixed_idx)[0]
        db = bs_map[a] - bs_map[b]
        lo, hi = np.percentile(db, 2.5), np.percentile(db, 97.5)
        p_pos = float(np.mean(db > 0))
        print(f"  {a:<34} - {b:<24} = {da:+.3f} [{lo:+.3f}, {hi:+.3f}] (P>0={p_pos:.3f})")

    # Correlation between score pairs within strata
    print("\n=== WITHIN-STRATUM SCORE CORRELATIONS (on mixed strata) ===")
    corr_pairs = [
        ("raw|mean_diff|L35", "HB_saved_band"),
        ("norm28|mean_diff|L35", "HB_saved_band"),
        ("norm28|logreg_C1.0|L35", "HB_saved_band"),
        ("raw|v_leak_perp(mean_diff)|L35", "HB_saved_band"),
        ("raw|v_leak_perp(mean_diff)|L35", "raw|mean_diff|L35"),
        ("norm28|v_leak_perp(mean_diff)|L35", "norm28|mean_diff|L35"),
        ("norm28|v_leak_perp(logreg_C1.0)|L35", "HB_saved_band"),
    ]
    for a, b in corr_pairs:
        r = within_stratum_corr(scores[a], scores[b], mixed_idx)
        print(f"  r({a:<34}, {b:<24}) = {r:+.3f}")


if __name__ == "__main__":
    main()
