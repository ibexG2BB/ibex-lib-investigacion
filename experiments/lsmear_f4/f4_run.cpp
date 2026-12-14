//============================================================================
// Experiment F4 (branch exp/lsmear-f4): run IbexOpt exactly like the
// ibexopt binary (same System, same DefaultOptimizerConfig, LSmear bisector).
//
// Usage:
//   f4_run <file.bch> [--seed S] [--timeout T] [--log e1.csv]
//          [--dual-log prefix [--var-every N] [--var-first N] [--raw-every N] [--raw-first N]]
//          [--v2] [--v2n]
//
//   --log       passive E1 bisection log (BisectionLog)
//   --dual-log  passive F2a log of the LSmear LP duals (LSmearDualLog), for verification runs only
//   --v2        F3 variant V2 (canonical LSmear: full bound multiplier in the score)
//   --v2n       F4 variant V2-N (implies --v2): when V2 has no usable variable, second
//               selection with the rounding-error threshold (experiments/lsmear_f4/PREREG_F4.md)
//
// C1 (F2b) is not exposed: it stays off (original LSmear LP) in every arm.
//
// Output: one line starting with "RESULT" with tab-separated key=value pairs,
// real numbers with 17 significant digits (identity tests), plus the passive
// LSmear counters.
//============================================================================

#include "ibex.h"

#include <cstdio>
#include <cstring>
#include <cstdlib>
#include <string>

using namespace ibex;

static const char* status_name(Optimizer::Status s) {
	switch (s) {
	case Optimizer::SUCCESS:           return "SUCCESS";
	case Optimizer::INFEASIBLE:        return "INFEASIBLE";
	case Optimizer::NO_FEASIBLE_FOUND: return "NO_FEASIBLE_FOUND";
	case Optimizer::UNBOUNDED_OBJ:     return "UNBOUNDED_OBJ";
	case Optimizer::TIME_OUT:          return "TIME_OUT";
	case Optimizer::UNREACHED_PREC:    return "UNREACHED_PREC";
	default:                           return "UNKNOWN";
	}
}

int main(int argc, char** argv) {
	if (argc<2) {
		fprintf(stderr, "usage: %s <file.bch> [--seed S] [--timeout T] [--log e1.csv] [--dual-log prefix ...] [--v2] [--v2n]\n", argv[0]);
		return 1;
	}
	const char* filename = argv[1];
	double seed = DefaultOptimizerConfig::default_random_seed;
	double timeout = -1;
	const char* logfile = NULL;
	const char* dualprefix = NULL;
	long var_every=10, var_first=100, raw_every=1000, raw_first=5;
	bool v2 = false;
	bool v2n = false;

	for (int i=2; i<argc; i++) {
		if (strcmp(argv[i],"--seed")==0 && i+1<argc) seed = atof(argv[++i]);
		else if (strcmp(argv[i],"--timeout")==0 && i+1<argc) timeout = atof(argv[++i]);
		else if (strcmp(argv[i],"--log")==0 && i+1<argc) logfile = argv[++i];
		else if (strcmp(argv[i],"--dual-log")==0 && i+1<argc) dualprefix = argv[++i];
		else if (strcmp(argv[i],"--var-every")==0 && i+1<argc) var_every = atol(argv[++i]);
		else if (strcmp(argv[i],"--var-first")==0 && i+1<argc) var_first = atol(argv[++i]);
		else if (strcmp(argv[i],"--raw-every")==0 && i+1<argc) raw_every = atol(argv[++i]);
		else if (strcmp(argv[i],"--raw-first")==0 && i+1<argc) raw_first = atol(argv[++i]);
		else if (strcmp(argv[i],"--v2")==0) v2 = true;
		else if (strcmp(argv[i],"--v2n")==0) { v2n = true; v2 = true; }
		else { fprintf(stderr, "unknown option %s\n", argv[i]); return 1; }
	}


	// --- same steps as src/bin/ibexopt.cpp ---
	System sys(filename, ExprNode::default_simpl_level);
	if (!sys.goal) { fprintf(stderr, "no goal in %s\n", filename); return 1; }

	DefaultOptimizerConfig config(sys);
	config.set_random_seed(seed);   // like ibexopt --random-seed (calls RNG::srand)
	if (timeout>0) config.set_timeout(timeout);

	Optimizer o(config);

	LSmear* ls = dynamic_cast<LSmear*>(&o.bsc);
	if (!ls) { fprintf(stderr, "the bisector is not LSmear\n"); return 1; }

	ls->set_keep_goal_row(false);  // C1 off in every arm (default, stated explicitly)
	ls->set_canonical_v2(v2);      // V2 (default false = original LSmear)
	ls->set_v2_noise_floor(v2n);   // V2-N (default false; only acts with V2)

	BisectionLog* log = NULL;
	if (logfile) {
		log = new BisectionLog(logfile);
		o.set_bisection_log(log);    // passive recording: the search is unchanged
	}
	LSmearDualLog* dlog = NULL;
	if (dualprefix) {
		dlog = new LSmearDualLog(dualprefix, var_every, var_first, raw_every, raw_first);
		ls->set_dual_log(dlog);      // passive recording: the search is unchanged
	}

	Optimizer::Status st = o.optimize(sys.box);

	double gap = o.get_loup() - o.get_uplo();

	// nvar = number of original variables; in the extended box the goal variable y has index nvar
	printf("RESULT\tfile=%s\tseed=%.17g\ttimeout=%.17g\tv2=%d\tv2n=%d\tstatus=%s\tnb_cells=%zu\ttime=%.6f"
			"\tuplo=%.17g\tloup=%.17g\tgap=%.17g\trel_prec=%.17g\tabs_prec=%.17g\tnvar=%d\tnctr=%d",
			filename, seed, timeout, v2?1:0, v2n?1:0, status_name(st), o.get_nb_cells(), o.get_time(),
			o.get_uplo(), o.get_loup(), gap, o.get_obj_rel_prec(), o.get_obj_abs_prec(),
			sys.nb_var, sys.nb_ctr);

	// passive LSmear counters
	printf("\tlsm_vtb=%ld\tlsm_getdual=%ld\tlsm_goal_skips=%ld\tlsm_lp_used=%ld",
			ls->nb_var_to_bisect, ls->nb_getdual, ls->nb_goal_row_skips, ls->nb_lp_decisions);
	printf("\tlsm_goal_kept_c1=%ld\tlsm_v2_rc_fail=%ld", ls->nb_goal_row_kept_c1, ls->nb_v2_rc_fail);
	printf("\tlsm_v2n_act=%ld\tlsm_v2n_win=%ld\tlsm_v2n_y=%ld", ls->nb_v2n_act, ls->nb_v2n_win, ls->nb_v2n_y);

	// the loup point, for a strict comparison of the runs
	const IntervalVector& p = o.get_loup_point();
	printf("\tloup_point=");
	if (p.is_empty()) printf("empty");
	else for (int i=0; i<p.size(); i++) printf("%s[%.17g,%.17g]", i? ";":"", p[i].lb(), p[i].ub());

	if (log) {
		printf("\tlog_rows=%ld\tlog_no_bisectable=%ld", log->nb_rows(), log->nb_no_bisectable());
		delete log; // flushes the file
	}
	if (dlog) {
		printf("\tdual_decisions=%ld", dlog->nb_decisions());
		delete dlog;
	}
	printf("\n");
	return 0;
}
