//============================================================================
// Experiment E2 pilot (branch exp/lsmear-e2): counterfactual bisections at
// LSmear near-ties, WITHOUT changing the search.
//
// Usage:
//   e2_run <file.bch> [--seed S] [--timeout T] [--log main.csv]
//          [--plan plan.csv --probe-out probes.csv [--reps R]]
//
// Without --plan: same as lbhist_run (E1). With --plan (requires --log):
// at each bisection listed in the plan for this file and seed, and for each
// candidate variable v, child side (left/right) and repetition, the process
// is duplicated with fork(). The copy splits the parent box on v with the same
// rule as IBEX, contracts the child exactly like Optimizer::contract_and_bound
// does up to the contractor (no upper bounding, ymax frozen at decision time),
// sends the result through a pipe and ends with _exit(). The main process only
// waits and records: its state is never modified.
//
// Repetitions: rep 0 = exact state of the search at decision time; rep r>0 =
// same, but the random generator (X-Taylor corners) is reseeded with a seed
// common to all the candidates of the box. Boxes flagged "replay" in the plan
// run rep 0 a second time (determinism check).
//============================================================================

#include "ibex.h"

#include <cstdio>
#include <cstring>
#include <cstdlib>
#include <cmath>
#include <ctime>
#include <map>
#include <string>
#include <vector>
#include <sstream>

#include <unistd.h>
#include <sys/types.h>
#include <sys/wait.h>

using namespace ibex;
using namespace std;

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

// child status (same codes as BisectionLog::ChildStatus)
enum { ST_ALIVE=0, ST_PRUNED_YMAX=1, ST_CTC_EMPTY=2, ST_FAILED=-9 };

struct PlanEntry {
	long row, node;
	char stratum;
	int chosen;
	vector<int> cands;   // cands[0] = LSmear's choice in stratum X, y in stratum Y
	int extra_y;         // -1 or the index of y, probed apart (stratum X)
	int replay;
};

struct ProbeResult {
	int status;
	int split_match;     // 1/0 for LSmear's choice, -1 otherwise
	double lb_ctc;
	double y_ub;
	double cpu_us;
};

static double thread_cpu_us() {
	struct timespec t;
	clock_gettime(CLOCK_THREAD_CPUTIME_ID, &t);
	return t.tv_sec*1e6 + t.tv_nsec/1e3;
}

/*
 * Exactly the steps of Optimizer::contract_and_bound up to (and including)
 * the call to the contractor. No upper bounding afterwards.
 */
static int contract_only(Optimizer& o, Cell& c, double ymax, double& lb, double& yub) {
	Interval& y=c.box[o.goal_var];
	y &= Interval(NEG_INFINITY,ymax);
	if (y.is_empty()) {
		c.box.set_empty();
		return ST_PRUNED_YMAX;
	} else {
		c.prop.update(BoxEvent(c.box,BoxEvent::CONTRACT,BitSet::singleton(o.n+1,o.goal_var)));
	}
	ContractContext context(c.prop);
	if (c.bisected_var!=-1) {
		context.impact.clear();
		context.impact.add(c.bisected_var);
		context.impact.add(o.goal_var);
	}
	o.ctc.contract(c.box, context);
	if (c.box.is_empty()) return ST_CTC_EMPTY;
	lb = y.lb();
	yub = y.ub();
	return ST_ALIVE;
}

class ForkProbe : public BisectionProbe {
public:
	ForkProbe(BisectionLog& log, const map<long,PlanEntry>& plan, const char* outfile,
			const char* file, double seed, int reps, int nvar) :
		log(log), plan(plan), file(file), seed(seed), reps(reps), nvar(nvar),
		nb_boxes(0), nb_contractions(0), nb_failures(0), nb_mismatch(0) {
		out = fopen(outfile, "w");
		if (!out) ibex_error("[e2_run] cannot open the probe output file");
		fprintf(out, "file,seed,row,node,depth,stratum,rank,var,is_chosen,is_y,is_extra,score,var_diam,"
				"side,rep,replay,status,lb_ctc,y_ub,cpu_us,split_match,parent_y_lb,ymax,loup\n");
	}

	~ForkProbe() { fclose(out); }

	void probe(Optimizer& o, const Cell& parent, const pair<Cell*,Cell*>& children, double ymax) {
		long row = log.nb_rows();     // index of the bisection being recorded
		map<long,PlanEntry>::const_iterator it = plan.find(row);
		if (it==plan.end()) return;
		const PlanEntry& e = it->second;

		// the plan comes from the E1 log: the box must be the same one
		int chosen = children.first->bisected_var;
		if (parent.id!=e.node || chosen!=e.chosen || log.get_path()!=BisectionLog::PATH_LSMEAR_LP
				|| log.nb_top_scores()<1 || log.top_var_at(0)!=chosen) {
			nb_mismatch++;
			return;
		}
		nb_boxes++;

		vector<int> vars(e.cands);
		if (e.extra_y>=0) vars.push_back(e.extra_y);

		int nrep_runs = reps + (e.replay ? 1 : 0);
		for (size_t k=0; k<vars.size(); k++) {
			int v = vars[k];
			double score = NAN;
			for (int t=0; t<log.nb_top_scores(); t++)
				if (log.top_var_at(t)==v) score = log.top_score_at(t);
			for (int r=0; r<nrep_runs; r++) {
				int rep = (r<reps) ? r : 0;        // the extra run is a replay of rep 0
				int replay = (r>=reps) ? 1 : 0;
				for (int side=0; side<2; side++) {
					ProbeResult res = run_in_child(o, parent, children, ymax, v, chosen, side, rep, row);
					nb_contractions++;
					if (res.status==ST_FAILED) nb_failures++;
					fprintf(out, "%s,%.17g,%ld,%ld,%u,%c,%d,%d,%d,%d,%d,%.17g,%.17g,%d,%d,%d,%d,%.17g,%.17g,%.3f,%d,%.17g,%.17g,%.17g\n",
							file, seed, row, parent.id, parent.depth, e.stratum, (int) k, v,
							v==chosen ? 1:0, v==nvar ? 1:0, (e.extra_y>=0 && k==vars.size()-1) ? 1:0,
							score, parent.box[v].diam(), side, rep, replay, res.status,
							res.lb_ctc, res.y_ub, res.cpu_us, res.split_match,
							parent.box[o.goal_var].lb(), ymax, o.get_loup());
				}
			}
		}
	}

	long nb_boxes, nb_contractions, nb_failures, nb_mismatch;

private:
	ProbeResult run_in_child(Optimizer& o, const Cell& parent, const pair<Cell*,Cell*>& children,
			double ymax, int v, int chosen, int side, int rep, long row) {
		ProbeResult res;
		res.status = ST_FAILED; res.split_match = -1; res.lb_ctc = NAN; res.y_ub = NAN; res.cpu_us = NAN;

		int fd[2];
		if (pipe(fd)!=0) return res;
		pid_t pid = fork();
		if (pid<0) { close(fd[0]); close(fd[1]); return res; }

		if (pid==0) {
			// ------------------ copy of the process: may modify anything ------------------
			close(fd[0]);
			ProbeResult cr;
			cr.status = ST_FAILED; cr.split_match = -1; cr.lb_ctc = NAN; cr.y_ub = NAN; cr.cpu_us = NAN;
			if (rep>0) RNG::srand((int) ((7919L*row + rep) % 2147483647L));
			// same split rule as LSmear in DefaultOptimizerConfig: relative position 0.5
			pair<Cell*,Cell*> cc = parent.bisect(BisectionPoint(v, DefaultOptimizerConfig::default_bisect_ratio, true));
			if (v==chosen)
				cr.split_match = (cc.first->box==children.first->box && cc.second->box==children.second->box) ? 1 : 0;
			Cell& ch = side==0 ? *cc.first : *cc.second;
			double t0 = thread_cpu_us();
			cr.status = contract_only(o, ch, ymax, cr.lb_ctc, cr.y_ub);
			cr.cpu_us = thread_cpu_us() - t0;
			ssize_t w = write(fd[1], &cr, sizeof(cr));
			_exit(w==(ssize_t) sizeof(cr) ? 0 : 1);   // _exit: no destructor, no stdio flush
		}

		// ------------------ main process: only waits and reads ------------------
		close(fd[1]);
		ProbeResult cr;
		size_t got = 0;
		while (got<sizeof(cr)) {
			ssize_t n = read(fd[0], ((char*) &cr)+got, sizeof(cr)-got);
			if (n<=0) break;
			got += n;
		}
		close(fd[0]);
		int wst = 0;
		waitpid(pid, &wst, 0);
		if (got==sizeof(cr) && WIFEXITED(wst) && WEXITSTATUS(wst)==0) res = cr;
		return res;
	}

	BisectionLog& log;
	const map<long,PlanEntry>& plan;
	const char* file;
	double seed;
	int reps, nvar;
	FILE* out;
};

static vector<string> split(const string& s, char sep) {
	vector<string> v; string tok; stringstream ss(s);
	while (getline(ss, tok, sep)) v.push_back(tok);
	return v;
}

// plan.csv: file,seed,row,node,stratum,chosen,cands,extra_y,replay,n_eligible,sample_rank
static map<long,PlanEntry> read_plan(const char* planfile, const char* file, double seed) {
	map<long,PlanEntry> plan;
	FILE* f = fopen(planfile, "r");
	if (!f) ibex_error("[e2_run] cannot open the plan");
	char buf[4096];
	bool header = true;
	while (fgets(buf, sizeof(buf), f)) {
		if (header) { header = false; continue; }
		string line(buf);
		while (!line.empty() && (line[line.size()-1]=='\n' || line[line.size()-1]=='\r')) line.erase(line.size()-1);
		vector<string> t = split(line, ',');
		if (t.size()<9) continue;
		if (t[0]!=file || atof(t[1].c_str())!=seed) continue;
		PlanEntry e;
		e.row = atol(t[2].c_str()); e.node = atol(t[3].c_str());
		e.stratum = t[4][0]; e.chosen = atoi(t[5].c_str());
		vector<string> c = split(t[6], ';');
		for (size_t i=0; i<c.size(); i++) e.cands.push_back(atoi(c[i].c_str()));
		e.extra_y = atoi(t[7].c_str()); e.replay = atoi(t[8].c_str());
		plan[e.row] = e;
	}
	fclose(f);
	return plan;
}

int main(int argc, char** argv) {
	if (argc<2) {
		fprintf(stderr, "usage: %s <file.bch> [--seed S] [--timeout T] [--log main.csv]"
				" [--plan plan.csv --probe-out probes.csv [--reps R]]\n", argv[0]);
		return 1;
	}
	const char* filename = argv[1];
	double seed = DefaultOptimizerConfig::default_random_seed;
	double timeout = -1;
	const char* logfile = NULL;
	const char* planfile = NULL;
	const char* probefile = NULL;
	int reps = 3;

	for (int i=2; i<argc; i++) {
		if (strcmp(argv[i],"--seed")==0 && i+1<argc) seed = atof(argv[++i]);
		else if (strcmp(argv[i],"--timeout")==0 && i+1<argc) timeout = atof(argv[++i]);
		else if (strcmp(argv[i],"--log")==0 && i+1<argc) logfile = argv[++i];
		else if (strcmp(argv[i],"--plan")==0 && i+1<argc) planfile = argv[++i];
		else if (strcmp(argv[i],"--probe-out")==0 && i+1<argc) probefile = argv[++i];
		else if (strcmp(argv[i],"--reps")==0 && i+1<argc) reps = atoi(argv[++i]);
		else { fprintf(stderr, "unknown option %s\n", argv[i]); return 1; }
	}
	if ((planfile==NULL) != (probefile==NULL) || (planfile && !logfile)) {
		fprintf(stderr, "--plan and --probe-out go together and require --log\n");
		return 1;
	}

	// --- same steps as src/bin/ibexopt.cpp ---
	System sys(filename, ExprNode::default_simpl_level);
	if (!sys.goal) { fprintf(stderr, "no goal in %s\n", filename); return 1; }

	DefaultOptimizerConfig config(sys);
	config.set_random_seed(seed);
	if (timeout>0) config.set_timeout(timeout);

	Optimizer o(config);

	BisectionLog* log = NULL;
	if (logfile) {
		log = new BisectionLog(logfile);
		o.set_bisection_log(log);
	}

	map<long,PlanEntry> plan;
	ForkProbe* probe = NULL;
	if (planfile) {
		plan = read_plan(planfile, filename, seed);
		probe = new ForkProbe(*log, plan, probefile, filename, seed, reps, sys.nb_var);
		o.bisection_probe = probe;   // observer only (see ForkProbe)
	}

	fflush(stdout); // nothing pending in stdio before any fork

	Optimizer::Status st = o.optimize(sys.box);

	printf("RESULT\tfile=%s\tseed=%.17g\ttimeout=%.17g\tstatus=%s\tnb_cells=%zu\ttime=%.6f"
			"\tuplo=%.17g\tloup=%.17g\trel_prec=%.17g\tabs_prec=%.17g\tnvar=%d\tnctr=%d",
			filename, seed, timeout, status_name(st), o.get_nb_cells(), o.get_time(),
			o.get_uplo(), o.get_loup(), o.get_obj_rel_prec(), o.get_obj_abs_prec(),
			sys.nb_var, sys.nb_ctr);
	const IntervalVector& p = o.get_loup_point();
	printf("\tloup_point=");
	if (p.is_empty()) printf("empty");
	else for (int i=0; i<p.size(); i++) printf("%s[%.17g,%.17g]", i? ";":"", p[i].lb(), p[i].ub());
	if (log) printf("\tlog_rows=%ld\tlog_no_bisectable=%ld", log->nb_rows(), log->nb_no_bisectable());
	if (probe) {
		printf("\tprobe_plan=%zu\tprobe_boxes=%ld\tprobe_contractions=%ld\tprobe_failures=%ld\tprobe_mismatch=%ld",
				plan.size(), probe->nb_boxes, probe->nb_contractions, probe->nb_failures, probe->nb_mismatch);
		delete probe;
	}
	if (log) delete log;
	printf("\n");
	return 0;
}
