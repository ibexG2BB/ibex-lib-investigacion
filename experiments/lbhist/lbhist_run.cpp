//============================================================================
// Experiment E1 (branch exp/lsmear-lbhist): run IbexOpt exactly like the
// ibexopt binary (same System, same DefaultOptimizerConfig, LSmear bisector)
// and optionally record every bisection in a CSV file.
//
// Usage:
//   lbhist_run <file.bch> [--seed S] [--timeout T] [--log out.csv]
//
// Output: one line starting with "RESULT" with tab-separated key=value pairs,
// all real numbers printed with 17 significant digits (identity tests).
//
// Compiled with -DLBHIST against the instrumented library; without it
// (against the unmodified library) the --log option is not available.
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
		fprintf(stderr, "usage: %s <file.bch> [--seed S] [--timeout T] [--log out.csv]\n", argv[0]);
		return 1;
	}
	const char* filename = argv[1];
	double seed = DefaultOptimizerConfig::default_random_seed;
	double timeout = -1;
	const char* logfile = NULL;

	for (int i=2; i<argc; i++) {
		if (strcmp(argv[i],"--seed")==0 && i+1<argc) seed = atof(argv[++i]);
		else if (strcmp(argv[i],"--timeout")==0 && i+1<argc) timeout = atof(argv[++i]);
		else if (strcmp(argv[i],"--log")==0 && i+1<argc) logfile = argv[++i];
		else { fprintf(stderr, "unknown option %s\n", argv[i]); return 1; }
	}

#ifndef LBHIST
	if (logfile) { fprintf(stderr, "--log requires the instrumented library (-DLBHIST)\n"); return 1; }
#endif

	// --- same steps as src/bin/ibexopt.cpp ---
	System sys(filename, ExprNode::default_simpl_level);
	if (!sys.goal) { fprintf(stderr, "no goal in %s\n", filename); return 1; }

	DefaultOptimizerConfig config(sys);
	config.set_random_seed(seed);   // like ibexopt --random-seed (calls RNG::srand)
	if (timeout>0) config.set_timeout(timeout);

	Optimizer o(config);

#ifdef LBHIST
	BisectionLog* log = NULL;
	if (logfile) {
		log = new BisectionLog(logfile);
		o.set_bisection_log(log);  // passive recording: the search is unchanged
	}
#endif

	Optimizer::Status st = o.optimize(sys.box);

	// nvar = number of original variables; in the extended box the goal variable y has index nvar
	printf("RESULT\tfile=%s\tseed=%.17g\ttimeout=%.17g\tstatus=%s\tnb_cells=%zu\ttime=%.6f"
			"\tuplo=%.17g\tloup=%.17g\trel_prec=%.17g\tabs_prec=%.17g\tnvar=%d\tnctr=%d",
			filename, seed, timeout, status_name(st), o.get_nb_cells(), o.get_time(),
			o.get_uplo(), o.get_loup(), o.get_obj_rel_prec(), o.get_obj_abs_prec(),
			sys.nb_var, sys.nb_ctr);

	// the loup point, for a strict comparison of the runs
	const IntervalVector& p = o.get_loup_point();
	printf("\tloup_point=");
	if (p.is_empty()) printf("empty");
	else for (int i=0; i<p.size(); i++) printf("%s[%.17g,%.17g]", i? ";":"", p[i].lb(), p[i].ub());

#ifdef LBHIST
	if (log) {
		printf("\tlog_rows=%ld\tlog_no_bisectable=%ld", log->nb_rows(), log->nb_no_bisectable());
		delete log; // flushes the file
	}
#endif
	printf("\n");
	return 0;
}
