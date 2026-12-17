"""F5-1 pilot, analyzer on real probe data with PERMUTED labels only (PREREG_F5-1.md section 12).

Run from experiments/:  python3 -I lsmear_f5/f51_pilot_null.py <outdir> <plan.csv> [B]
Checks, on the pilot boxes, that (a) random relabellings e1 <-> e2 never give FAVORABLE/DESFAVORABLE and (b) the
exclusion and loss rules act on real tables. Labels are always permuted: no Delta with the real labels is computed.
"""
import sys
import os

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import f51_analyze as A  # noqa: E402


def main(outdir, plan_csv, B=2000):
    fails = []

    def check(name, cond, info=""):
        print(f"  [{'ok' if cond else 'FAIL'}] {name}" + (f"  ({info})" if info else ""))
        if not cond:
            fails.append(name)

    def run(seed, exclusions=None):
        b, l1, l2 = A.load(outdir, plan_csv, permute=seed)
        return A.run_analysis(b, l1, l2, B=B, min_x=1, min_inst=1, exclusions=exclusions, log=lambda s: None,
                              full=False)

    print("1. 20 random relabellings (seeds 1..20)")
    cnt = {}
    for s in range(1, 21):
        o = run(s)
        cnt[o["verdict"]] = cnt.get(o["verdict"], 0) + 1
    check("no FAVORABLE / DESFAVORABLE under the null", not ({"FAVORABLE", "DESFAVORABLE"} & set(cnt)), str(cnt))

    plan = pd.read_csv(plan_csv)
    prim = plan[(plan.stratum == "X") & plan.has_ub.astype(bool)]
    print("2. exclusion and loss rules on the pilot tables (labels permuted, seed 20261217)")
    seed = 20261217
    o = run(seed, pd.DataFrame({"box_id": prim.box_id[:1], "reason": "test exclusion"}))
    check("1 of 20 primary boxes excluded (5 %) -> analysis continues with 19",
          not o["stopped"] and o["P"]["P-A"]["n_boxes"] == 19, f"stopped={o['stopped']}")
    o = run(seed, pd.DataFrame({"box_id": prim.box_id[:3], "reason": "test exclusion"}))
    check("3 of 20 excluded (15 %) -> STOP", o["stopped"] and abs(o["loss_rule"]["frac"] - 0.15) < 1e-12)
    run1 = prim[(prim.inst == "harker") & (prim.tree == "V2")].box_id
    o = run(seed, pd.DataFrame({"box_id": run1, "reason": "I1 run excluded"}))
    check("a whole run (harker, V2) excluded -> STOP (whole (instance, tree) lost)", o["stopped"]
          and o["loss_rule"]["whole_pairs_lost"] == [("harker", "V2")], str(o["loss_rule"]["whole_pairs_lost"]))
    b, l1, l2 = A.load(outdir, plan_csv, permute=seed)
    o = A.run_analysis(b, l1, l2, B=B, min_x=1, min_inst=3, log=lambda s: None, full=False)
    check("fewer instances than required (2 < 3) -> STOP", o["stopped"] and o["loss_rule"]["instances_left"] == 2)
    b, l1, l2 = A.load(outdir, plan_csv, permute=seed)
    b.loc[b.box_id == prim.box_id.iloc[0], "fail"] = 1
    o = A.run_analysis(b, l1, l2, B=B, min_x=1, min_inst=1, log=lambda s: None, full=False)
    check("a box with a failed copy (I8) is excluded, not replaced", o["exclusions"].get("I8 failure") == 1
          and o["P"]["P-A"]["n_boxes"] == 19, str(o["exclusions"]))
    print(f"\n{len(fails)} failures" + (f": {fails}" if fails else ""))
    return 1 if fails else 0


if __name__ == "__main__":
    a = sys.argv[1:]
    sys.exit(main(a[0], a[1], int(a[2]) if len(a) > 2 else 2000))
