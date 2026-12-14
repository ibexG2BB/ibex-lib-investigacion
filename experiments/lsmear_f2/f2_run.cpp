//============================================================================
// Experiments F2a / F2b (branch exp/lsmear-f2): run IbexOpt exactly like the
// ibexopt binary (same System, same DefaultOptimizerConfig, LSmear bisector).
//
// Usage:
//   f2_run <file.bch> [--seed S] [--timeout T] [--log e1.csv]
//          [--dual-log prefix [--var-every N] [--var-first N] [--raw-every N] [--raw-first N]]
//          [--c1]
//
//   --log       passive E1 bisection log (BisectionLog)
//   --dual-log  passive F2a log of the LSmear LP duals (LSmearDualLog); C1 must be off
//   --c1        F2b variant C1: keep the goal row in the LSmear LP (only if compiled with -DF2_C1)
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
		fprintf(stderr, "usage: %s <file.bch> [--seed S] [--timeout T] [--log e1.csv] [--dual-log prefix ...] [--c1]\n", argv[0]);
		return 1;
	}
	const char* filename = argv[1];
	double seed = DefaultOptimizerConfig::default_random_seed;
	double timeout = -1;
	const char* logfile = NULL;
	const char* dualprefix = NULL;
	long var_every=10, var_first=100, raw_every=1000, raw_first=5;
	bool c1 = false;

	for (int i=2; i<argc; i++) {
		if (strcmp(argv[i],"--seed")==0 && i+1<argc) seed = atof(argv[++i]);
		else if (strcmp(argv[i],"--timeout")==0 && i+1<argc) timeout = atof(argv[++i]);
		else if (strcmp(argv[i],"--log")==0 && i+1<argc) logfile = argv[++i];
		else if (strcmp(argv[i],"--dual-log")==0 && i+1<argc) dualprefix = argv[++i];
		else if (strcmp(argv[i],"--var-every")==0 && i+1<argc) var_every = atol(argv[++i]);
		else if (strcmp(argv[i],"--var-first")==0 && i+1<argc) var_first = atol(argv[++i]);
		else if (strcmp(argv[i],"--raw-every")==0 && i+1<argc) raw_every = atol(argv[++i]);
		else if (strcmp(argv[i],"--raw-first")==0 && i+1<argc) raw_first = atol(argv[++i]);
		else if (strcmp(argv[i],"--c1")==0) c1 = true;
		else { fprintf(stderr, "unknown option %s\n", argv[i]); return 1; }
	}

#ifndef F2_C1
	if (c1) { fprintf(stderr, "--c1 requires the library with the C1 option (-DF2_C1)\n"); return 1; }
#endif
	if (c1 && dualprefix) { fprintf(stderr, "F2a (--dual-log) and C1 (--c1) are not combined\n"); return 1; }

	// --- same steps as src/bin/ibexopt.cpp ---
	System sys(filename, ExprNode::default_simpl_level);
	if (!sys.goal) { fprintf(stderr, "no goal in %s\n", filename); return 1; }

	DefaultOptimizerConfig config(sys);
	config.set_random_seed(seed);   // like ibexopt --random-seed (calls RNG::srand)
	if (timeout>0) config.set_timeout(timeout);

	Optimizer o(config);

	LSmear* ls = dynamic_cast<LSmear*>(&o.bsc);
	if (!ls) { fprintf(stderr, "the bisector is not LSmear\n"); return 1; }

#ifdef F2_C1
	ls->set_keep_goal_row(c1);     // C1 (default false = original LSmear)
#endif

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
	printf("RESULT\tfile=%s\tseed=%.17g\ttimeout=%.17g\tc1=%d\tstatus=%s\tnb_cells=%zu\ttime=%.6f"
			"\tuplo=%.17g\tloup=%.17g\tgap=%.17g\trel_prec=%.17g\tabs_prec=%.17g\tnvar=%d\tnctr=%d",
			filename, seed, timeout, c1?1:0, status_name(st), o.get_nb_cells(), o.get_time(),
			o.get_uplo(), o.get_loup(), gap, o.get_obj_rel_prec(), o.get_obj_abs_prec(),
			sys.nb_var, sys.nb_ctr);

	// passive LSmear counters
	printf("\tlsm_vtb=%ld\tlsm_getdual=%ld\tlsm_goal_skips=%ld\tlsm_lp_used=%ld",
			ls->nb_var_to_bisect, ls->nb_getdual, ls->nb_goal_row_skips, ls->nb_lp_decisions);
#ifdef F2_C1
	printf("\tlsm_goal_kept_c1=%ld", ls->nb_goal_row_kept_c1);
#endif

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
