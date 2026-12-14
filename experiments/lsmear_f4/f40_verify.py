#!/usr/bin/env python3
"""
F4-0 verifications (PREREG_F4.md section 4) on the logged runs of the three arms.

usage: python3 -I f40_verify.py <out.txt>     (run from experiments/lsmear_f4)

Inputs (all produced by run_f4.sh, see README):
  results/identity_off_A.tsv            f4_run without options, group A, seeds 1-3, 300 s
  results/logged_{v1,v2,v2n}_{H,L,D}.tsv RESULT lines of the logged runs
  data/{v1,v2,v2n}/{e1,dual}             E1 and dual logs of the logged runs
  ../lbhist/results/base_A.tsv           reference of I1
  ../lsmear_f2/data/f2a/{A,B}            reference logs of I1b (original LSmear, F2a)
  ../lsmear_f3/data/verif                reference logs of I2 (V2, F3)
  results/toys_output.txt, data/toys     toys (T)

Tests:
  I1  f4_run without options = base A (57 runs: status, cells, loup, uplo, ...)
  I1b V1 logs (E1, .dec, .var, .raw) = F2a logs, byte for byte (H, L) / common prefix (D)
  I2  V2 logs = F3 verification logs, byte for byte (H, L) / common prefix (D)
  I3  V2-N logs = V2 logs up to the first rescue (path 8); complete identity without rescue
  I4  V2-N active choice = passive prediction in every decision; at the first rescue the
      prediction recorded in the V2 run (same box by I3) = the active V2-N choice;
      counters and E1 path-8 rows consistent with the dual log
  C1  structural zeros: (a) no x with lin_r=1 above eps (all decisions, 81 runs);
      (b) no structurally linear x above eps (sampled rows); (c) no rescue picks a linear x;
      max V2/eps of linear x and distribution of rho/(u S) against R+2 (reported)
  C2  lsm_v2_rc_fail = 0 in every V2 / V2-N run
  T   toys: program output = hand computation (toys/README.md)
Exit code 0 iff every test passes.
"""
import sys, os, gzip, glob, json, re, subprocess, math

OUT = sys.argv[1]
ARMS = ["v1", "v2", "v2n"]
STRATA = {"H": 300, "L": 300, "D": 60}
U = 2.0 ** -53
report = []
fails = []


def say(s=""):
    print(s)
    report.append(s)


def check(name, ok, detail=""):
    say(f"{name}: {'PASS' if ok else 'FAIL'}  {detail}")
    if not ok:
        fails.append(name)


def load_result(path):
    runs = {}
    for line in open(path):
        if line.startswith("RESULT"):
            d = dict(t.split("=", 1) for t in line.rstrip("\n").split("\t")[1:])
            runs[(d["file"], d.get("seed", "?"))] = d
    return runs


def name_of(f, s):
    return re.sub(r"\.bch$", "", f.replace("benchs/optim/", "").replace("/", "__")) + f"__s{s}"


def lines_gz(path):
    with gzip.open(path, "rt") as fh:
        return fh.read().splitlines()


def inst(stratum):
    return [l.strip() for l in open(f"instances_{stratum}.txt") if l.strip() and not l.startswith("#")]


RUNS = [(st, f, s) for st in STRATA for f in inst(st) for s in (1, 2, 3)]
RES = {a: {} for a in ARMS}
for a in ARMS:
    for st in STRATA:
        RES[a].update(load_result(f"results/logged_{a}_{st}.tsv"))

DUAL_EXT = [".dec.csv.gz", ".var.csv.gz", ".raw.jsonl.gz"]


def compare_lines(a, b, full):
    """full: identical lists; otherwise the shorter must be a prefix of the longer."""
    if full:
        if a == b:
            return True, len(a)
        k = next((i for i in range(min(len(a), len(b))) if a[i] != b[i]), min(len(a), len(b)))
        return False, k
    k = min(len(a), len(b))
    d = next((i for i in range(k) if a[i] != b[i]), None)
    return d is None, k if d is None else d


def compare_run_logs(name, ref_e1, ref_dual, cand_e1, cand_dual, full):
    out = []
    files = [(os.path.join(ref_e1, name + ".csv.gz"), os.path.join(cand_e1, name + ".csv.gz"))]
    files += [(os.path.join(ref_dual, name + e), os.path.join(cand_dual, name + e)) for e in DUAL_EXT]
    ok_all = True
    for r, c in files:
        if not (os.path.exists(r) and os.path.exists(c)):
            out.append(f"missing {r if not os.path.exists(r) else c}")
            ok_all = False
            continue
        ok, k = compare_lines(lines_gz(r), lines_gz(c), full)
        if not ok:
            out.append(f"{os.path.basename(c)} differs at line {k}")
            ok_all = False
    return ok_all, out


# ------------------------------------------------------------------ I1
say("== I1: f4_run without options vs lbhist base A")
r = subprocess.run([sys.executable, "-I", "compare_identity.py", "../lbhist/results/base_A.tsv",
                    "results/identity_off_A.tsv", "I1"], capture_output=True, text=True)
say(r.stdout.strip())
m = re.search(r"compared=(\d+) identical=(\d+)", r.stdout)
check("I1", r.returncode == 0 and m and m.group(1) == "57" and m.group(2) == "57", "(57/57 required)")

# ------------------------------------------------------------------ I1b, I2
for test, arm, refs in [("I1b", "v1", {"H": "../lsmear_f2/data/f2a/A", "L": "../lsmear_f2/data/f2a/A",
                                       "D": "../lsmear_f2/data/f2a/B"}),
                        ("I2", "v2", {st: "../lsmear_f3/data/verif" for st in STRATA})]:
    say(f"\n== {test}: {arm} logs vs {'F2a' if arm == 'v1' else 'F3 verification'} logs")
    n_ok = 0
    for st, f, s in RUNS:
        name = name_of(f, s)
        full = st != "D"
        ok, det = compare_run_logs(name, refs[st] + "/e1", refs[st] + "/dual",
                                   f"data/{arm}/e1", f"data/{arm}/dual", full)
        n_ok += ok
        say(f"  {name:<28} {'identical' if full else 'prefix'}: {'OK' if ok else 'DIFF ' + '; '.join(det)}")
    check(test, n_ok == len(RUNS), f"{n_ok}/{len(RUNS)} runs")


# ------------------------------------------------------------------ helpers on .v2n.csv
def read_v2n(arm, name):
    rows = lines_gz(f"data/{arm}/dual/{name}.v2n.csv.gz")
    hdr = rows[0].split(",")
    return hdr, [dict(zip(hdr, l.split(","))) for l in rows[1:]], rows


def first_raw(arm, name):
    with gzip.open(f"data/{arm}/dual/{name}.raw.jsonl.gz", "rt") as fh:
        return json.loads(fh.readline())


def struct_linear(raw):
    """x columns (not y) whose Jacobian entries over the box of the first decision have width <= 8u mag."""
    n, g = raw["n"], raw["goal_var"]
    lin = set()
    for j in range(n):
        if j == g:
            continue
        ok = True
        for lo_row, hi_row in zip(raw["J_lb"], raw["J_ub"]):
            lo, hi = lo_row[j], hi_row[j]
            mg = max(abs(lo), abs(hi))
            if not (hi - lo <= 8 * U * mg):
                ok = False
                break
        if ok:
            lin.add(j)
    return lin


def cut_lines_by_dec(lines, d_max, is_json):
    """header + data lines whose decision index <= d_max (files are ordered by dec)."""
    out = [lines[0]] if not is_json else []
    for l in (lines if is_json else lines[1:]):
        d = int(re.match(r'\{"dec":(\d+)', l).group(1)) if is_json else int(l.split(",", 1)[0])
        if d > d_max:
            break
        out.append(l)
    return out


# ------------------------------------------------------------------ I3 and I4
say("\n== I3: V2-N logs vs V2 logs (identical up to the first rescue, path 8)")
say("== I4: V2-N active choice vs passive computation")
i3_ok = i4_ok = 0
first_rescue = {}
for st, f, s in RUNS:
    name = name_of(f, s)
    full = st != "D"
    hdr, rows, raw_n = read_v2n("v2n", name)
    hdr2, rows2, raw_2 = read_v2n("v2", name)
    res = [r for r in rows if r["lvar_fin"] != r["lvar"]]
    d0 = int(res[0]["dec"]) if res else None
    b0 = int(res[0]["bis"]) if res else None
    first_rescue[name] = (d0, b0)
    det = []
    # ---- I3
    ok3 = True
    e1n = lines_gz(f"data/v2n/e1/{name}.csv.gz")
    e1v = lines_gz(f"data/v2/e1/{name}.csv.gz")
    if d0 is None:
        ok, det3 = compare_run_logs(name, "data/v2/e1", "data/v2/dual", "data/v2n/e1", "data/v2n/dual", full)
        ok3 &= ok
        det += det3
        # .v2n.csv: identical except the column v2n_on
        iv = hdr.index("v2n_on")
        strip = lambda L: [",".join(c for k, c in enumerate(l.split(",")) if k != iv) for l in L]
        ok, k = compare_lines(strip(raw_2), strip(raw_n), full)
        if not ok:
            ok3 = False
            det.append(f"v2n.csv differs at line {k}")
        what = "no rescue: complete identity" if full else "no rescue: common prefix"
    else:
        # E1 rows before the rescue row b0 (row column = index of the data line)
        a, b = e1v[:b0 + 1], e1n[:b0 + 1]
        ok, k = compare_lines(a, b, full)
        if not ok:
            ok3 = False
            det.append(f"E1 differs at line {k} (< rescue row {b0})")
        hdr_e1 = e1n[0].split(",")
        if len(e1n) > b0 + 1:
            p8 = e1n[b0 + 1].split(",")[hdr_e1.index("path")]
            if p8 != "8":
                ok3 = False
                det.append(f"E1 row {b0} has path {p8}, not 8")
        for e, js in [(".dec.csv.gz", False), (".var.csv.gz", False), (".raw.jsonl.gz", True)]:
            a = cut_lines_by_dec(lines_gz(f"data/v2/dual/{name}{e}"), d0, js)
            b = cut_lines_by_dec(lines_gz(f"data/v2n/dual/{name}{e}"), d0, js)
            ok, k = compare_lines(a, b, full)
            if not ok:
                ok3 = False
                det.append(f"{e} differs at line {k} (decisions <= {d0})")
        what = f"identical up to first rescue (dec {d0}, E1 row {b0})"
    i3_ok += ok3
    # ---- I4
    ok4 = True
    bad = [r["dec"] for r in rows if r["lvar_fin"] != r["pred"]]
    bad1 = [r["dec"] for r in rows if r["lvar"] != r["v2_win"]]
    if bad or bad1:
        ok4 = False
        det.append(f"active!=passive in {len(bad)} decisions, first-pass!=v2_win in {len(bad1)}")
    R = RES["v2n"][(f, str(s))]
    gv = int(R["nvar"])  # goal variable index in the extended box
    n_act = sum(r["act_case"] in ("1", "2") for r in rows)
    n_win = len(res)
    n_y = sum(r["lvar_fin"] == str(gv) for r in res)
    if (str(n_act), str(n_win), str(n_y)) != (R["lsm_v2n_act"], R["lsm_v2n_win"], R["lsm_v2n_y"]):
        ok4 = False
        det.append(f"counters {R['lsm_v2n_act']},{R['lsm_v2n_win']},{R['lsm_v2n_y']} vs log {n_act},{n_win},{n_y}")
    # E1 path-8 rows = rescues, same variable
    hdr_e1 = e1n[0].split(",")
    ip, iv_, ir = hdr_e1.index("path"), hdr_e1.index("var"), hdr_e1.index("row")
    p8 = {int(c[ir]): c[iv_] for c in (l.split(",") for l in e1n[1:]) if c[ip] == "8"}
    resc = {int(r["bis"]): r["lvar_fin"] for r in res}
    # the last decision of a time-limited run may have no E1 row
    if full and p8 != resc or not full and any(p8.get(k) != v for k, v in resc.items() if k in p8) \
            or not full and set(p8) - set(resc):
        ok4 = False
        det.append(f"E1 path-8 rows {len(p8)} vs rescues {len(resc)}")
    # at the first rescue: prediction recorded in the V2 run on the same box
    pred_v2 = None
    if d0 is not None:
        m2 = [r for r in rows2 if int(r["dec"]) == d0]
        if m2:
            pred_v2 = m2[0]["pred"]
            if pred_v2 != res[0]["lvar_fin"]:
                ok4 = False
                det.append(f"V2-run prediction at dec {d0} = {pred_v2} != active {res[0]['lvar_fin']}")
        elif full:
            ok4 = False
            det.append(f"V2 run has no decision {d0}")
    i4_ok += ok4
    say(f"  {name:<28} decisions {len(rows):6d}  act {n_act:5d}  rescues {n_win:5d} (y {n_y:5d})  "
        f"I3 {what}: {'OK' if ok3 else 'FAIL'}  I4: {'OK' if ok4 else 'FAIL'}"
        + (f" (V2-run prediction at first rescue = {pred_v2}, active = {res[0]['lvar_fin']})" if d0 is not None else "")
        + ("  " + "; ".join(det) if det else ""))
check("I3", i3_ok == len(RUNS), f"{i3_ok}/{len(RUNS)} runs")
check("I4", i4_ok == len(RUNS), f"{i4_ok}/{len(RUNS)} runs")

# ------------------------------------------------------------------ C1
say("\n== C1: structural zeros (all decisions of the 81 logged runs)")
tot_dec = tot_linr = above_linr = 0
max_linr_ratio = 0.0
max_struct_ratio = 0.0
above_struct = n_struct_rows = 0
resc_lin = resc_total = 0
rho_all, rho_lin, rho_over = [], [], 0
for arm in ARMS:
    for st, f, s in RUNS:
        name = name_of(f, s)
        hdr, rows, _ = read_v2n(arm, name)
        raw = first_raw(arm, name)
        slin = struct_linear(raw)
        for r in rows:
            tot_dec += 1
            tot_linr += int(r["n_x_linr"])
            above_linr += int(r["n_x_linr_above"])
            x = float(r["max_linr_ratio"])
            if not math.isnan(x):
                max_linr_ratio = max(max_linr_ratio, x)
            rm = float(r["rho_max"])
            if not math.isnan(rm):
                rho_all.append(rm / (int(r["R"]) + 2))
                rho_over += rm > int(r["R"]) + 2
            rl = float(r["rho_linr_max"])
            if not math.isnan(rl):
                rho_lin.append(rl / (int(r["R"]) + 2))
            if arm == "v2n" and r["lvar_fin"] != r["lvar"]:
                resc_total += 1
                j = int(r["lvar_fin"])
                if r["n2_win_linr"] == "1" or j in slin:
                    resc_lin += 1
        for l in lines_gz(f"data/{arm}/dual/{name}.v2nvar.csv.gz")[1:]:
            c = l.split(",")
            j, elig = int(c[1]), c[2] == "1"
            if elig and j in slin:
                n_struct_rows += 1
                ratio = float(c[7])
                if not math.isnan(ratio):
                    max_struct_ratio = max(max_struct_ratio, ratio)
                if float(c[4]) > float(c[6]):
                    above_struct += 1


def q(v, p):
    v = sorted(v)
    return v[min(len(v) - 1, int(p * len(v)))] if v else float("nan")


say(f"  decisions {tot_dec}; x with lin_r=1 (decision x variable pairs) {tot_linr}; above eps: {above_linr}; "
    f"max V2/eps of lin_r x: {max_linr_ratio:.4g}")
say(f"  sampled rows of structurally linear x: {n_struct_rows}; above eps: {above_struct}; max V2/eps: {max_struct_ratio:.4g}")
say(f"  rescues (V2-N runs): {resc_total}; choosing a linear x (lin_r or structural): {resc_lin}")
say(f"  rho/(u S) / (R+2), max over eligible variables per decision: median {q(rho_all, .5):.3g}, "
    f"p99 {q(rho_all, .99):.3g}, max {max(rho_all) if rho_all else float('nan'):.3g}; decisions with rho > (R+2) u S: {rho_over}")
say(f"  same, over lin_r x only: median {q(rho_lin, .5):.3g}, p99 {q(rho_lin, .99):.3g}, "
    f"max {max(rho_lin) if rho_lin else float('nan'):.3g}  (reported, not a pass condition)")
check("C1", above_linr == 0 and above_struct == 0 and resc_lin == 0,
      "(a) lin_r above eps = 0, (b) structural above eps = 0, (c) linear rescues = 0")

# ------------------------------------------------------------------ C2
say("\n== C2: reduced costs always read (V2, V2-N)")
fails_rc = [(a, k) for a in ("v2", "v2n") for k, d in RES[a].items() if d.get("lsm_v2_rc_fail") != "0"]
check("C2", not fails_rc, f"runs with lsm_v2_rc_fail != 0: {len(fails_rc)} of {len(RES['v2']) + len(RES['v2n'])}")

# ------------------------------------------------------------------ T
say("\n== T: toys (expected values: toys/README.md)")
txt = open("results/toys_output.txt").read()
blocks = dict(re.findall(r"### (T\d):.*?\n(.*?)(?=\n### T\d|\Z)", txt, re.S))
exp = {"T1": ("x1", "SSR_NO_LVAR (4)", "y", "LSMEAR_LP_V2N (8)", "v2n_act=1 v2n_win=1 v2n_y=1"),
       "T2": ("x1", "SSR_NO_LVAR (4)", "x1", "LSMEAR_LP_V2N (8)", "v2n_act=1 v2n_win=1 v2n_y=0"),
       "T3": ("x1", "LSMEAR_LP (1)", "x1", "LSMEAR_LP (1)", "v2n_act=0 v2n_win=0 v2n_y=0")}
t_ok = True
for t, (v2v, v2p, nv, npth, cnt) in exp.items():
    b = blocks.get(t, "")
    m2 = re.search(r"\[V2\] var_to_bisect -> (\S+)\s+path (.*?)\s+counters", b)
    mn = re.search(r"\[V2N\] var_to_bisect -> (\S+)\s+path (.*?)\s+counters: (v2n_act=\d+ v2n_win=\d+ v2n_y=\d+)", b)
    ok = bool(m2 and mn) and (m2.group(2), mn.group(1), mn.group(2), mn.group(3)) == (v2p, nv, npth, cnt)
    # passive row: lvar_fin == pred
    vr = open(f"data/toys/{t}.v2n.csv").read().splitlines()
    h = vr[0].split(",")
    d = dict(zip(h, vr[1].split(",")))
    ok &= d["lvar_fin"] == d["pred"] and d["n_x_linr_above"] == "0"
    t_ok &= ok
    say(f"  {t}: V2 -> {m2.group(1) if m2 else '?'} [{m2.group(2) if m2 else '?'}], "
        f"V2-N -> {mn.group(1) if mn else '?'} [{mn.group(2) if mn else '?'}] {mn.group(3) if mn else ''}; "
        f"passive pred {d['pred']} = active {d['lvar_fin']}: {'OK' if ok else 'FAIL'}")
check("T", t_ok)

say("\n" + ("ALL F4-0 TESTS PASS" if not fails else "FAILED: " + ", ".join(fails)))
open(OUT, "w").write("\n".join(report) + "\n")
sys.exit(0 if not fails else 1)
