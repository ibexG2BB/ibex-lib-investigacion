"""F5-1 driver (PREREG_F5-1.md). Runs f51_run; computes nothing about V1 vs V2.

Run from experiments/ with python3 -I. Every IBEX run starts in the repository root, with the instance path
benchs/optim/<cat>/<name>.bch, like the logged runs of F4 (the RESULT line carries that path).

  prepare <plan.csv> <stops.csv> <outdir>
      one run_plan.csv per logged run (inst, tree, seed) of the plan, plus runs.csv (stop row, paths, command).
      Repetition seeds: s(inst, tree, seed, row, r) = low 31 bits of sha256("F5-1|rng|inst|tree|seed|row|r"),
      r = 1..7, identical for e1 and e2 (common random numbers).
  run <runner> <outdir> [--no-probe] [--jobs N]
      replays every run of <outdir>/runs.csv (probes on, or --no-probe for I6), logs into <outdir>/{probe,noprobe}/,
      gzipped afterwards. Output of each run: <prefix>.{box,l1,l2}.csv, <prefix>.e1.csv.gz, dual logs, .out.
  i2 <runner> <outdir> [--jobs N]
      test I2: seed 1, both trees, F5-1 instances whose logged F4 run ended without the time limit, same timeout;
      probes off, logging on. Writes i2_results.tsv and i2_logs/ (compared by f51_checks.py).
"""
import csv
import gzip
import hashlib
import os
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.normpath(os.path.join(HERE, ".."))
ROOT = os.path.normpath(os.path.join(EXP, ".."))
sys.path.insert(0, HERE)
import f50_lib  # noqa: E402

REPS_SEEDED = 7  # repetitions 1..7 (level 1 uses 1..7, level 2 uses 1..3)


def rep_seed(inst, tree, seed, row, r):
    h = hashlib.sha256(f"F5-1|rng|{inst}|{tree}|{seed}|{row}|{r}".encode()).hexdigest()
    return int(h, 16) & 0x7FFFFFFF


def logged_runs():
    """(inst, tree, seed) -> logged F4 run (E1, dual prefix, category) for the arms V1 and V2."""
    out = {}
    for r in f50_lib.runs():
        if r["arm"] in ("V1", "V2") and r["source"] in ("DEV", "F42"):
            out[(r["inst"], r["arm"], int(r["seed"]))] = r
    return out


def prepare(plan_csv, stops_csv, outdir):
    import pandas as pd
    plan = pd.read_csv(plan_csv)
    stops = pd.read_csv(stops_csv)
    lr = logged_runs()
    os.makedirs(f"{outdir}/plans", exist_ok=True)
    rows = []
    for st in stops.itertuples(index=False):
        key = (st.inst, st.tree, int(st.seed))
        run = lr[key]
        sub = plan[(plan.inst == st.inst) & (plan.tree == st.tree) & (plan.seed == st.seed)].sort_values("bis")
        assert len(sub) == st.boxes, key
        assert sub.bis.max() <= st.stop_row, key
        name = f"{st.inst}__{st.tree}__s{st.seed}"
        p = f"{outdir}/plans/{name}.csv"
        with open(p, "w", newline="") as fh:
            w = csv.writer(fh, lineterminator="\n")
            w.writerow(["box_id", "row", "node", "dec", "chosen", "e1", "e2", "stratum", "det1", "det2", "seeds"])
            for b in sub.itertuples(index=False):
                seeds = ";".join(str(rep_seed(st.inst, st.tree, int(st.seed), int(b.bis), r))
                                 for r in range(1, REPS_SEEDED + 1))
                w.writerow([b.box_id, int(b.bis), int(b.node), int(b.dec), int(b.var), int(b.v1_win), int(b.v2_win),
                            b.stratum, int(b.det1), int(b.det2), seeds])
        rows.append(dict(name=name, inst=st.inst, tree=st.tree, seed=int(st.seed), stop_row=int(st.stop_row),
                         boxes=int(st.boxes), cat=run["cat"], bch=f"benchs/optim/{run['cat']}/{st.inst}.bch",
                         f4_e1=run["e1"], f4_dual=run["dual"], plan=p))
    with open(f"{outdir}/runs.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} runs, {sum(r['boxes'] for r in rows)} boxes -> {outdir}/runs.csv")


def gzip_file(p):
    if os.path.exists(p):
        with open(p, "rb") as fi, gzip.GzipFile(p + ".gz", "wb", compresslevel=6, mtime=0) as fo:
            shutil.copyfileobj(fi, fo)
        os.remove(p)


DUAL_EXT = (".dec.csv", ".var.csv", ".v2n.csv", ".v2nvar.csv", ".raw.jsonl")


def one_replay(runner, r, sub, no_probe):
    pre = f"{sub}/{r['name']}"
    args = [runner, r["bch"], "--seed", str(r["seed"]), "--log", pre + ".e1.csv", "--dual-log", pre,
            "--plan", r["plan"], "--out", pre, "--stop-row", str(r["stop_row"])]
    if r["tree"] == "V2":
        args.append("--v2")
    if no_probe:
        args.append("--no-probe")
    t0 = time.time()
    with open(pre + ".out", "w") as fo, open(pre + ".err", "w") as fe:
        rc = subprocess.call(args, cwd=ROOT, stdout=fo, stderr=fe)
    wall = time.time() - t0
    with open(pre + ".wall", "w") as fw:
        fw.write(f"{wall:.3f}\n")
    for ext in (".e1.csv",) + DUAL_EXT:
        gzip_file(pre + ext)
    return r["name"], rc, wall


def run(runner, outdir, no_probe=False, jobs=4):
    runner = os.path.abspath(runner)
    sub = f"{outdir}/{'noprobe' if no_probe else 'probe'}"
    os.makedirs(sub, exist_ok=True)
    rows = list(csv.DictReader(open(f"{outdir}/runs.csv")))
    for r in rows:
        r["seed"] = int(r["seed"])
        r["plan"] = os.path.abspath(r["plan"])
    with ThreadPoolExecutor(jobs) as ex:
        for name, rc, wall in ex.map(lambda r: one_replay(runner, r, os.path.abspath(sub), no_probe), rows):
            print(f"{name}\trc={rc}\twall={wall:.1f}", flush=True)


def logged_result_lines():
    """RESULT lines of the logged F4 runs (arms V1 and V2), keyed by (inst, tree, seed)."""
    res = {}
    for arm, tree in (("v1", "V1"), ("v2", "V2")):
        files = [f"{EXP}/lsmear_f4/results/logged_{arm}_{s}.tsv" for s in ("D", "H", "L")] + \
                [f"{EXP}/lsmear_f4/results/f42b_logged_{arm}_{s}.tsv" for s in ("E", "D2")]
        for f in files:
            for line in open(f):
                if not line.startswith("RESULT"):
                    continue
                kv = dict(x.split("=", 1) for x in line.rstrip("\n").split("\t")[1:])
                inst = os.path.basename(kv["file"]).replace(".bch", "")
                res[(inst, tree, int(float(kv["seed"])))] = (line.rstrip("\n"), kv)
    return res


def one_i2(runner, inst, tree, kv, d):
    pre = f"{d}/{inst}__{tree}__s1"
    args = [runner, kv["file"], "--seed", "1", "--timeout", kv["timeout"], "--log", pre + ".e1.csv",
            "--dual-log", pre]
    if tree == "V2":
        args.append("--v2")
    out = subprocess.run(args, cwd=ROOT, capture_output=True, text=True).stdout
    for ext in (".e1.csv",) + DUAL_EXT:
        gzip_file(pre + ext)
    lines = [x for x in out.splitlines() if x.startswith("RESULT")]
    return inst, tree, lines[0] if lines else ""


def i2(runner, outdir, jobs=4):
    runner = os.path.abspath(runner)
    insts = [x.strip() for x in open(f"{HERE}/results/f51_plan/instances_F5-1.txt")
             if x.strip() and not x.startswith("#")]
    res = logged_result_lines()
    d = os.path.abspath(f"{outdir}/i2_logs")
    os.makedirs(d, exist_ok=True)
    todo = []
    for inst in insts:
        for tree in ("V1", "V2"):
            line, kv = res[(inst, tree, 1)]
            if kv["status"] != "TIME_OUT":
                todo.append((inst, tree, kv))
    with ThreadPoolExecutor(jobs) as ex:
        out = list(ex.map(lambda t: one_i2(runner, *t, d), todo))
    with open(f"{outdir}/i2_results.tsv", "w") as fh:
        for inst, tree, line in out:
            fh.write(f"{inst}\t{tree}\t{line}\n")
    print(f"I2: {len(out)} runs -> {outdir}/i2_results.tsv")


if __name__ == "__main__":
    cmd = sys.argv[1]
    jobs = int(sys.argv[sys.argv.index("--jobs") + 1]) if "--jobs" in sys.argv else 4
    if cmd == "prepare":
        prepare(*sys.argv[2:5])
    elif cmd == "run":
        run(sys.argv[2], sys.argv[3], no_probe="--no-probe" in sys.argv, jobs=jobs)
    elif cmd == "i2":
        i2(sys.argv[2], sys.argv[3], jobs=jobs)
    else:
        sys.exit(__doc__)
