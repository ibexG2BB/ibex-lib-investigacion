"""F5-1 integrity tests I1-I8 (PREREG_F5-1.md section 12) and technical checks of the probes.

Run from experiments/:  python3 -I lsmear_f5/f51_checks.py <outdir> <plan.csv> <resultdir>
<outdir> is a directory prepared and run by f51_drive.py (runs.csv, probe/, noprobe/, optionally i2_results.tsv and
i2_logs/). Only integrity and technical facts are computed: nothing here compares V1 with V2 (no Delta between e1 and
e2 with the real labels).
"""
import gzip
import hashlib
import io
import math
import os
import sys

import numpy as np
import pandas as pd


def read_csv(*a, **k):
    """pandas' default float parser can be off by one ulp: exact parsing (round trip of the %.17g output)"""
    k.setdefault("float_precision", "round_trip")
    return pd.read_csv(*a, **k)

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import f51_drive  # noqa: E402

VAR_EVERY, VAR_FIRST = 10, 100  # gating of the per-variable rows in the logged F4 runs (f4_run defaults)
DUAL = (".dec.csv", ".v2n.csv", ".raw.jsonl", ".var.csv", ".v2nvar.csv")
ST = {0: "ALIVE", 1: "PRUNED_YMAX", 2: "CTC_EMPTY", 4: "EPSBOX", -9: "FAILED"}


def rd(p):
    return gzip.open(p).read() if p.endswith(".gz") else open(p, "rb").read()


def sha(b):
    return hashlib.sha256(b).hexdigest()


def result_kv(path):
    for line in open(path):
        if line.startswith("RESULT"):
            return dict(x.split("=", 1) for x in line.rstrip("\n").split("\t")[1:])
    return None


def same(a, b):
    """identical values (floats printed with %.17g: == is bit equality up to the sign of zero); NaN == NaN"""
    a, b = np.asarray(a, float), np.asarray(b, float)
    return (a == b) | (np.isnan(a) & np.isnan(b))


def drop_forced(b):
    """keep the header and the per-variable rows of decisions that the F4 gating writes anyway"""
    lines = b.split(b"\n")
    out = [lines[0]]
    for ln in lines[1:]:
        if not ln:
            continue
        d = int(ln.split(b",", 1)[0])
        if d < VAR_FIRST or d % VAR_EVERY == 0:
            out.append(ln)
    return b"\n".join(out) + b"\n"


def decs_present(b):
    return set(int(ln.split(b",", 1)[0]) for ln in b.split(b"\n")[1:] if ln)


def main(outdir, plan_csv, resdir, psub="probe", nsub="noprobe"):
    os.makedirs(resdir, exist_ok=True)
    rep = []

    def say(s=""):
        rep.append(s)
        print(s)

    runs = read_csv(f"{outdir}/runs.csv")
    plan = read_csv(plan_csv)
    say(f"# F5-1 integrity checks: {outdir}")
    say(f"runs: {len(runs)}, plan boxes: {len(plan)}")

    # ------------------------------------------------------------------ outputs of the probe runs
    box, l1, l2, res = [], [], [], {}
    for r in runs.itertuples(index=False):
        pre = f"{outdir}/{psub}/{r.name}"
        res[r.name] = result_kv(pre + ".out")
        box.append(read_csv(pre + ".box.csv"))
        l1.append(read_csv(pre + ".l1.csv"))
        l2.append(read_csv(pre + ".l2.csv"))
    box = pd.concat(box, ignore_index=True)
    l1 = pd.concat(l1, ignore_index=True)
    l2 = pd.concat(l2, ignore_index=True)
    box = box.merge(plan[["box_id", "inst", "tree", "seed", "stratum", "bis", "node", "dec", "var", "v1_win", "v2_win",
                          "has_ub", "det1", "det2", "L_ymax"]], on="box_id", how="right", suffixes=("", "_plan"))
    say(f"probe rows: box {len(box)}, l1 {len(l1)}, l2 {len(l2)}")
    for name, kv in res.items():
        say(f"  RESULT {name}: status={kv and kv['status']} boxes={kv and kv['probe_boxes']}/{kv and kv['probe_plan']}"
            f" mismatch={kv and kv['probe_mismatch']} coincide={kv and kv['probe_coincide']} l1={kv and kv['probe_l1']}"
            f" l2={kv and kv['probe_l2']} failures={kv and kv['probe_failures']}")

    # ------------------------------------------------------------------ I1
    say("\n## I1: logs of the replay vs logs of the F4 run (byte prefix up to the stop row)")
    i1_fail = []
    cov = []
    for r in runs.itertuples(index=False):
        pre = f"{outdir}/{psub}/{r.name}"
        e1 = rd(pre + ".e1.csv.gz")
        f4 = rd(r.f4_e1)
        nrows = e1.count(b"\n") - 1
        ok = {"e1": f4.startswith(e1) and nrows == r.stop_row + 1}
        for ext in DUAL:
            a = rd(pre + ext + ".gz")
            b = rd(r.f4_dual + ext + ".gz")
            if ext in (".var.csv", ".v2nvar.csv"):
                ok[ext] = b.startswith(drop_forced(a))
                have = decs_present(a)
                pd_ = set(plan[(plan.inst == r.inst) & (plan.tree == r.tree) & (plan.seed == r.seed)].dec)
                cov.append((r.name, ext, len(pd_), len(pd_ & have)))
            else:
                ok[ext] = b.startswith(a)
        bad = [k for k, v in ok.items() if not v]
        say(f"  {r.name}: e1 rows {nrows} (stop_row+1 = {r.stop_row + 1}); "
            + ("OK" if not bad else f"FAIL {bad}"))
        if bad:
            i1_fail.append(r.name)
    for name, ext, n, h in cov:
        say(f"  forced rows {name} {ext}: {h}/{n} plan decisions present")
    say(f"I1: {'PASS' if not i1_fail else 'FAIL ' + str(i1_fail)}")

    # ------------------------------------------------------------------ I2
    say("\n## I2: new binary, probes off, logging on, seed 1, logged F4 runs that ended without the time limit")
    i2p = f"{outdir}/i2_results.tsv"
    if os.path.exists(i2p):
        ref = f51_drive.logged_result_lines()
        lr = f51_drive.logged_runs()
        n_ok, bad = 0, []
        log_ok, log_bad = 0, []
        for line in open(i2p):
            inst, tree, out = line.rstrip("\n").split("\t", 2)
            kv = dict(x.split("=", 1) for x in out.split("\t")[1:]) if out.startswith("RESULT") else {}
            kv0 = ref[(inst, tree, 1)][1]
            diff = [k for k in set(kv0) | set(kv) if k != "time" and kv0.get(k) != kv.get(k)]
            if diff:
                bad.append((inst, tree, diff))
            else:
                n_ok += 1
            run = lr[(inst, tree, 1)]
            pre = f"{outdir}/i2_logs/{inst}__{tree}__s1"
            ident = rd(pre + ".e1.csv.gz") == rd(run["e1"]) and all(
                rd(pre + ext + ".gz") == rd(run["dual"] + ext + ".gz") for ext in DUAL)
            if ident:
                log_ok += 1
            else:
                log_bad.append((inst, tree))
        say(f"  RESULT identical except time: {n_ok}/{n_ok + len(bad)}" + (f"; differences: {bad}" if bad else ""))
        say(f"  (extra) E1 and dual logs identical byte for byte to F4: {log_ok}/{log_ok + len(log_bad)}"
            + (f"; differences: {log_bad}" if log_bad else ""))
        say(f"I2: {'PASS' if not bad else 'FAIL'}")
    else:
        say("I2: not run in this directory")

    # ------------------------------------------------------------------ I5 (row validation), I8 (failures)
    say("\n## I5: validation of every plan row (node, chosen variable, path, decision; v1_win and v2_win offline)")
    v1v2 = []
    for r in runs.itertuples(index=False):
        dec = read_csv(f"{outdir}/{psub}/{r.name}.dec.csv.gz", usecols=["dec", "bis", "v1_win", "v2_win"])
        v1v2.append(dec.assign(inst=r.inst, tree=r.tree, seed=r.seed))
    v1v2 = pd.concat(v1v2, ignore_index=True)
    chk = box.merge(v1v2, on=["inst", "tree", "seed", "dec"], how="left", suffixes=("", "_rep"))
    chk["off_ok"] = (chk.bis_rep == chk.bis) & (chk.v1_win_rep == chk.v1_win) & (chk.v2_win_rep == chk.v2_win)
    chk["on_ok"] = (chk.valid == 1) & (chk.node == chk.node_plan) & (chk.chosen == chk["var"]) \
        & (chk.e1 == chk.v1_win) & ((chk.e2 == chk.v2_win) | (chk.v2_win < 0))
    missing = chk.row.isna().sum()
    i5_bad = chk[~(chk.off_ok & chk.on_ok)]
    say(f"  boxes reached {chk.row.notna().sum()}/{len(chk)}; online+offline OK {len(chk) - len(i5_bad)}; "
        f"excluded {len(i5_bad)} (not reached: {missing})")
    say(f"I5: {len(i5_bad)} boxes excluded" + (f": {list(i5_bad.box_id)}" if len(i5_bad) else ""))

    say("\n## I8: fork / pipe failures, unsplittable choice")
    i8 = box[(box.fail > 0) | (box.nobis > 0)]
    say(f"  boxes with failures {int((box.fail > 0).sum())}, with an unsplittable choice {int((box.nobis > 0).sum())};"
        f" failed L1 copies {int((l1.status == -9).sum())}, failed L2 copies {int((l2.ok == 0).sum())}")
    say(f"I8: {len(i8)} boxes excluded")

    # ------------------------------------------------------------------ I3
    say("\n## I3: rep 0, choice of the tree itself: children vs the E1 row of the search")
    e1rows = []
    for r in runs.itertuples(index=False):
        e = read_csv(f"{outdir}/{psub}/{r.name}.e1.csv.gz",
                        usecols=["row", "L_status", "L_lb_ctc", "R_status", "R_lb_ctc", "y_lb", "L_ymax", "R_ymax"],
                        dtype=str)
        e["row"] = e.row.astype(int)
        e = e.rename(columns={"y_lb": "E1_y_lb", "L_ymax": "E1_L_ymax", "R_ymax": "E1_R_ymax"})
        e1rows.append(e.assign(inst=r.inst, tree=r.tree, seed=r.seed))
    e1rows = pd.concat(e1rows, ignore_index=True)
    # same parent state and frozen UB for both choices: one parent, one ymax per box (by construction); they must be
    # those of the search, bit for bit (E1: y_lb of the parent, ymax given to the left child)
    pb = box[box.valid == 1].merge(e1rows, on=["inst", "tree", "seed", "row"])
    same_lb = [float(a_).hex() == float(b_).hex() for a_, b_ in zip(pb.lb_p, pb.E1_y_lb)]
    same_ym = [float(a_).hex() == float(b_).hex() for a_, b_ in zip(pb.ymax, pb.E1_L_ymax)]
    say(f"  parent y.lb and frozen ymax of the probe = those of the search (E1 y_lb, L_ymax): "
        f"{sum(same_lb)}/{len(pb)} and {sum(same_ym)}/{len(pb)}")
    own = l1[(l1.rep == 0) & (l1.replay == 0)].merge(box[["box_id", "chosen", "inst", "tree", "seed", "row"]],
                                                       on="box_id")
    own = own[own["var"] == own.chosen].merge(e1rows, on=["inst", "tree", "seed", "row"])

    def child_ok(st, lb, est, elb):
        est = int(est)
        if est in (1, 2):
            return st == est
        return st == 0 and float(elb).hex() == float(lb).hex()  # E1 status 0/3/4/5: alive after the contractor

    own["okL"] = [child_ok(s, lb, es, el) for s, lb, es, el in zip(own.status, own.lb, own.L_status, own.L_lb_ctc)]
    own["okR"] = [child_ok(s, lb, es, el) for s, lb, es, el in zip(own.status, own.lb, own.R_status, own.R_lb_ctc)]
    left = own[own.side == 0]
    right = own[own.side == 1]
    rate_l = 1 - left.okL.mean()
    say(f"  left child: {int(left.okL.sum())}/{len(left)} identical (status and lb_ctc bit for bit); "
        f"failure rate {rate_l:.4f} (stop if > 0.01)")
    say(f"  right child (reported only): {int(right.okR.sum())}/{len(right)} identical")
    sm = own.split_match
    say(f"  split of the own choice identical to the search's split: {int((sm == 1).sum())}/{len(sm)}")
    o2 = l2[(l2.rep == 0) & (l2.replay == 0)].merge(box[["box_id", "chosen", "inst", "tree", "seed", "row"]],
                                                      on="box_id")
    o2 = o2[o2["var"] == o2.chosen].merge(e1rows, on=["inst", "tree", "seed", "row"])
    okL2 = [child_ok(s, lb, es, el) for s, lb, es, el in zip(o2.init_status_L, o2.init_lb_L, o2.L_status, o2.L_lb_ctc)]
    okR2 = [child_ok(s, lb, es, el) for s, lb, es, el in zip(o2.init_status_R, o2.init_lb_R, o2.R_status, o2.R_lb_ctc)]
    say(f"  (level 2, sequential L then R, reported only) initial left child = E1: {sum(okL2)}/{len(okL2)}; "
        f"initial right child = E1: {sum(okR2)}/{len(okR2)}")
    say(f"I3: {'PASS' if rate_l <= 0.01 else 'FAIL'}")

    # ------------------------------------------------------------------ I4
    say("\n## I4: det1/det2 boxes: repetitions 0 and 1 run again by a new repetition process")
    k1 = ["box_id", "choice", "rep", "side"]
    m1 = ["status", "lb", "yub", "logvol", "split_match"]
    a = l1[l1.replay == 0].set_index(k1)[m1]
    b = l1[l1.replay == 1].set_index(k1)[m1]
    j = b.join(a, rsuffix="_0", how="left")
    eq1 = np.all([same(j[c], j[c + "_0"]) for c in m1], axis=0)
    k2 = ["box_id", "choice", "rep"]
    m2 = [c for c in l2.columns if c not in k2 + ["var", "replay", "cpu_us"]]
    a2 = l2[l2.replay == 0].set_index(k2)[m2]
    b2 = l2[l2.replay == 1].set_index(k2)[m2]
    j2 = b2.join(a2, rsuffix="_0", how="left")
    eq2 = np.all([same(j2[c], j2[c + "_0"]) for c in m2], axis=0)
    say(f"  level 1: {int(eq1.sum())}/{len(eq1)} replayed probes identical "
        f"(rep 0: {int(eq1[j.index.get_level_values('rep') == 0].sum())}, "
        f"rep 1: {int(eq1[j.index.get_level_values('rep') == 1].sum())})")
    say(f"  level 2: {int(eq2.sum())}/{len(eq2)} replayed rollouts identical (all fields except CPU)")
    say(f"I4: {'PASS' if eq1.all() and eq2.all() else 'FAIL'}")

    # ------------------------------------------------------------------ I6
    say("\n## I6: logs of the search with probes vs without probes")
    i6_bad = []
    # I6 is a test of the pilot (PREREG section 12): a directory without the no-probe runs skips it
    for r in (runs.itertuples(index=False) if os.path.isdir(f"{outdir}/{nsub}") else []):
        hp = [sha(rd(f"{outdir}/{psub}/{r.name}{ext}.gz")) for ext in (".e1.csv",) + DUAL]
        hn = [sha(rd(f"{outdir}/{nsub}/{r.name}{ext}.gz")) for ext in (".e1.csv",) + DUAL]
        kvp, kvn = result_kv(f"{outdir}/{psub}/{r.name}.out"), result_kv(f"{outdir}/{nsub}/{r.name}.out")
        same_res = all(kvp[k] == kvn[k] for k in ("status", "stop_row", "log_rows", "dual_decisions"))
        ok = hp == hn and same_res
        say(f"  {r.name}: {'identical' if ok else 'DIFFERENT'} (6 logs; RESULT status/rows/decisions)")
        if not ok:
            i6_bad.append(r.name)
    if not os.path.isdir(f"{outdir}/{nsub}"):
        say("I6: not run in this directory (no runs without probes; I6 is a test of the pilot)")
    else:
        say(f"I6: {'PASS' if not i6_bad else 'FAIL ' + str(i6_bad)}")

    # ------------------------------------------------------------------ I7
    say("\n## I7: SmearSumRelative computed in a copy vs the logged choice (stratum N, trees of V2)")
    n = box[box.stratum == "N"]
    nv2 = n[n.tree == "V2"]
    ok7 = (nv2.ssr == nv2.chosen) & (nv2.ssr_bisectable == 1)
    say(f"  V2 trees: {int(ok7.sum())}/{len(nv2)} identical")
    nv1 = n[n.tree == "V1"]
    say(f"  V1 trees (no logged reference): SSR computed and splittable in {int((nv1.ssr_bisectable == 1).sum())}"
        f"/{len(nv1)}; e1 = e2 (no probe, Delta = 0 by definition) in {int(n.coincide.sum())}/{len(n)} N boxes")
    say(f"I7: {'PASS' if ok7.all() else 'FAIL'}")

    # ------------------------------------------------------------------ technical checks (no V1 vs V2 comparison)
    say("\n## Technical checks of the probes")
    valid = box[(box.valid == 1) & (box.fail == 0) & (box.nobis == 0) & (box.coincide == 0)]
    say(f"  boxes probed: {len(valid)} (X {int((valid.stratum == 'X').sum())}, Y {int((valid.stratum == 'Y').sum())},"
        f" N {int((valid.stratum == 'N').sum())}); with UB {int(np.isfinite(valid.ymax).sum())},"
        f" without UB {int((~np.isfinite(valid.ymax)).sum())}")
    m = l1[l1.replay == 0].merge(box[["box_id", "lb_p", "ymax"]], on="box_id")
    say("  level 1 status counts: " + ", ".join(f"{ST[k]} {v}" for k, v in m.status.value_counts().items()))
    alive = m[m.status == 0]
    say(f"  alive children with lb >= lb of P: {int((alive.lb >= alive.lb_p).sum())}/{len(alive)}")
    noub = m[~np.isfinite(m.ymax)]
    say(f"  without UB: PRUNED_YMAX {int((noub.status == 1).sum())} (must be 0) of {len(noub)} children")
    # CRN: the same seeds for e1 and e2 is structural (one repetition process per repetition); the repetitions must
    # change the random stream: count (box, choice, side) whose lb varies across the 8 repetitions
    g = l1[(l1.replay == 0) & (l1.status == 0)].groupby(["box_id", "choice", "side"]).lb
    nun = g.nunique()
    say(f"  repetitions: (box, choice, side) with an lb that varies across reps: {int((nun > 1).sum())}/{len(nun)}")
    r0 = l1[(l1.replay == 0)].pivot_table(index=["box_id", "choice", "side"], columns="rep", values="lb",
                                           aggfunc="first")
    same_r1 = int(((r0[1] == r0[0]) | (r0[1].isna() & r0[0].isna())).sum())
    say(f"  rep 1 identical to rep 0 in {same_r1}/{len(r0)} (box, choice, side)")
    # level 2
    L = l2[(l2.replay == 0) & (l2.ok == 1)]
    mono = np.ones(len(L), bool)
    for a_, b_ in zip(["minlb_0", "minlb_1", "minlb_2", "minlb_4", "minlb_8"],
                      ["minlb_1", "minlb_2", "minlb_4", "minlb_8", "minlb_16"]):
        mono &= (L[b_] >= L[a_]) | ~np.isfinite(L[b_])
    say(f"  level 2: rollouts {len(L)}; minimum LB non-decreasing over the checkpoints: {int(mono.sum())}/{len(L)}")
    closed = L.k_close >= 0
    full = (L.nbis_total == 16) | closed
    say(f"  level 2: 16 bisections done or subtree closed: {int(full.sum())}/{len(L)}; closed {int(closed.sum())}"
        f" (k_close {sorted(L.k_close[closed].unique().tolist())}); eps/unsplittable terminal cells in"
        f" {int((L.nterm_16 > 0).sum())} rollouts; NoBisectable {int(L.n_nobis.sum())}")
    cps = [1, 2, 4, 8, 16]
    okcp = np.ones(len(L), bool)
    for k in cps:
        okcp &= (L[f"nbis_{k}"] == k) | (closed & (L[f"nbis_{k}"] == L.k_close) & (L.k_close < k))
    say(f"  level 2: number of bisections at each checkpoint = k (or the closing step): {int(okcp.sum())}/{len(L)}")
    sw = L[L.first_var_L >= 0]
    say(f"  level 2: first continuation of the left child bisects the same variable as the probed choice:"
        f" {int((sw.first_var_L == sw['var']).sum())}/{len(sw)} (technical: the bisector of the tree is active)")
    # timing
    say("\n## Time")
    for r in runs.itertuples(index=False):
        w = {}
        for sub in (psub, nsub):
            p = f"{outdir}/{sub}/{r.name}.wall"
            w[sub] = float(open(p).read()) if os.path.exists(p) else float("nan")
        cpu = box[(box.inst == r.inst) & (box.tree == r.tree)].cpu_box_s.sum()
        say(f"  {r.name}: wall with probes {w[psub]:.1f} s, without {w[nsub]:.1f} s, boxes {r.boxes}")
    with open(f"{resdir}/checks.txt", "w") as fh:
        fh.write("\n".join(rep) + "\n")
    # boxes excluded by the integrity tests, for f51_analyze.py --exclusions (never replaced): every box of a run that
    # fails I1, boxes that fail I5 (online or offline) and boxes with an I8 failure
    exc = [(b_, "I1 run excluded") for n_ in i1_fail for b_ in box.box_id[
        (box.inst + "__" + box.tree + "__s" + box.seed.astype(str)) == n_]]
    seen = set(b_ for b_, _ in exc)
    exc += [(b_, "I5 validation") for b_ in i5_bad.box_id if b_ not in seen]
    seen |= set(i5_bad.box_id)
    exc += [(b_, "I8 failure") for b_ in i8.box_id if b_ not in seen]
    pd.DataFrame(exc, columns=["box_id", "reason"]).to_csv(f"{resdir}/exclusions.csv", index=False)


if __name__ == "__main__":
    main(*sys.argv[1:6])
