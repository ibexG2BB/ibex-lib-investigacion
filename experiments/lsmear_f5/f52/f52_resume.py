#!/usr/bin/env python3
"""F5-2: integrity check before (re)starting a phase. Never deletes data: anything removed from a result file is
appended to <file>.discarded with a timestamp, and the event is written to the run log.

usage:
  f52_resume.py timed  <plan_timed_X.tsv> <out.tsv>   -> keeps only complete pairs (both arms, final run of each),
                                                         lines that match the plan (file, seed, order); moves a torn
                                                         last line or an incomplete trailing block to .discarded
  f52_resume.py logged <plan_logged.tsv> <out_v1.tsv> <out_v2.tsv> <jobs_todo.tsv>
                                                      -> writes the jobs that have no RESULT line yet (resume list);
                                                         a job with one CRASH line is run once more (retry, as in
                                                         the timed phases); with two CRASH lines it is a result
Exit 1 if a complete line contradicts the plan (that must be investigated, not repaired).
"""
import os
import sys
import time

STAMP = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def parse(line):
    return dict(kv.split("=", 1) for kv in line.rstrip("\n").split("\t")[1:] if "=" in kv)


def discard(path, lines, why):
    with open(path + ".discarded", "a") as fh:
        for l in lines:
            fh.write(f"# {STAMP} {why}\n{l.rstrip(chr(10))}\n")
    print(f"descartadas {len(lines)} líneas de {os.path.basename(path)}: {why}")


def timed(plan_path, out):
    plan = {}
    for l in list(open(plan_path))[1:]:
        k, inst, path, seed, order, maxrep, st = l.rstrip("\n").split("\t")
        plan[k] = (path, seed, order.split(","), int(maxrep))
    if not os.path.exists(out):
        return
    raw = open(out).read()
    lines = raw.split("\n")
    torn = []
    if lines and lines[-1] != "":        # the last line has no newline: torn by an interruption
        torn = [lines[-1]]
    lines = [l for l in lines[:-1]]
    bad = [l for l in lines if not l.startswith("RESULT") or "\tts=" not in l]
    good = [l for l in lines if l not in bad]
    groups = {}
    for l in good:
        d = parse(l)
        groups.setdefault((d["pair"], d["rep"]), []).append((l, d))
    keep, drop = [], []
    for (k, rep), ls in groups.items():
        path, seed, order, maxrep = plan[k]
        for l, d in ls:
            if (d["file"] != path or str(int(float(d["seed"]))) != seed or int(rep) > maxrep
                    or d["arm"] != order[int(d["pos"])]):
                print(f"línea que contradice el plan (pair={k}): {l[:200]}", file=sys.stderr)
                sys.exit(1)
        arms = {d["arm"] for _, d in ls}
        final = {}
        for _, d in ls:
            final[d["arm"]] = d
        ok = arms == set(order) and all(d["status"] != "CRASH" or d["retry"] == "1" for d in final.values())
        (keep if ok else drop).extend(l for l, _ in ls)
    if torn or bad or drop:
        discard(out, torn + bad + drop, "bloque incompleto o línea cortada por una interrupción")
        tmp = out + ".tmp"
        with open(tmp, "w") as fh:
            for l in lines:
                if l in keep:
                    fh.write(l + "\n")
        os.replace(tmp, out)
    print(f"{os.path.basename(out)}: {len({(d['pair'], d['rep']) for l, d in ((l, parse(l)) for l in keep)})} "
          f"repeticiones completas")


def logged(plan_path, out1, out2, todo):
    done = set()
    for arm, out in (("V1", out1), ("V2", out2)):
        if not os.path.exists(out):
            continue
        raw = open(out).read()
        lines = raw.split("\n")
        torn = [lines[-1]] if lines and lines[-1] != "" else []
        full = [l for l in lines[:-1] if l.startswith("RESULT")]
        if torn:
            discard(out, torn, "línea cortada por una interrupción")
            with open(out + ".tmp", "w") as fh:
                fh.write("".join(l + "\n" for l in full))
            os.replace(out + ".tmp", out)
        crash = {}
        for l in full:
            d = parse(l)
            key = (d["file"], str(int(float(d["seed"]))), arm)
            if d["status"] == "CRASH":
                crash[key] = crash.get(key, 0) + 1
            else:
                done.add(key)
        done |= {k for k, c in crash.items() if c >= 2}   # a CRASH is retried once, as in the timed phases
    n = 0
    with open(todo, "w") as fh:
        for l in list(open(plan_path))[1:]:
            j, inst, path, seed, arm = l.rstrip("\n").split("\t")
            if (path, seed, arm) not in done:
                fh.write(l)
                n += 1
    print(f"corridas con registro pendientes: {n}")


if __name__ == "__main__":
    if sys.argv[1] == "timed":
        timed(sys.argv[2], sys.argv[3])
    elif sys.argv[1] == "logged":
        logged(*sys.argv[2:6])
    else:
        sys.exit("usage: f52_resume.py timed|logged ...")
