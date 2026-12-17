//============================================================================
// Experiment F5-1 (branch exp/lsmear-f5): same-box probes where V1 and V2 choose
// different variables (experiments/lsmear_f5/PREREG_F5-1.md). Observation only:
// no heuristic is added and no decision of LSmear is changed.
//
// Usage:
//   f51_run <file.bch> [--seed S] [--timeout T] [--v2] [--log e1.csv]
//           [--dual-log prefix [--var-every N] [--var-first N] [--raw-every N] [--raw-first N]]
//           [--plan run_plan.csv --out outprefix --stop-row R [--no-probe]
//            [--reps1 8] [--reps2 4] [--K 16]]
//
// Without --plan: exactly f4_run (experiments/lsmear_f4/f4_run.cpp) for the arms V1 (default)
// and V2 (--v2): same System, DefaultOptimizerConfig, LSmear options and RESULT line (test I2).
//
// With --plan (requires --log and --dual-log): replay of a logged F4 run (same arm and seed)
// that stops after E1 row R (deterministic rule, no time limit). The per-variable dual-log rows
// of the planned decisions are forced (passive). At each planned bisection the process is
// duplicated with fork() for every (choice, child side, repetition) of level 1 and every
// (choice, repetition) of level 2; the copies send their result through a pipe and end with
// _exit(). The main process only waits and records: its state is never modified.
//   level 1: split the parent on the choice at the midpoint, contract ONE child exactly like
//            Optimizer::contract_and_bound up to the contractor (y<=ymax frozen at decision
//            time, no upper bounding);
//   level 2: split, contract both children one after the other (same steps, plus the CHANGE
//            event and the eps-box test of contract_and_bound), then K bisections with the
//            bisector of the run (LSmear V1 or V2) on the lowest-LB open cell of a local heap
//            (ties: insertion order), same contraction, UB frozen, no upper bounding.
// Repetitions: rep 0 = exact state of the search (test I3); rep r>0 = RNG::srand(seed_r) with seed_r
// from the plan, common to both choices (common random numbers). One repetition process per repetition calls
// RNG::srand once (its cost grows with the seed) and its own copies run the probes of that repetition.
// Stratum N (e2 = -1 in the plan): e2 is the SmearSumRelative choice on the parent, computed
// in a copy with the same extended system, eps_x and OptimLargestFirst as LSmear's fallback.
// --no-probe: same replay, same stop rule and forced rows, no fork (test I6).
//============================================================================

#include "ibex.h"

#include <cstdio>
#include <cstring>
#include <cstdlib>
#include <cmath>
#include <ctime>
#include <limits>
#include <map>
#include <string>
#include <vector>
#include <sstream>

#include <unistd.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <fcntl.h>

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

// child status (0-2: same codes as BisectionLog::ChildStatus)
enum { ST_ALIVE=0, ST_PRUNED_YMAX=1, ST_CTC_EMPTY=2, ST_EPSBOX=4, ST_FAILED=-9 };

static const int NCP = 6;
static const int CP[NCP] = { 0, 1, 2, 4, 8, 16 };   // level-2 checkpoints (number of continuation bisections)

struct PlanEntry {
	string box_id;
	long row, node, dec;
	int chosen, e1, e2;     // e2 = -1: SSR computed in a copy (stratum N)
	char stratum;
	int det1, det2;
	vector<int> seeds;      // seeds of repetitions 1..7
};

struct L1Result {
	int status, split_match;
	double lb, yub, logvol, cpu_us;
};

struct L2Result {
	int ok;
	double minlb[NCP], logvol[NCP];
	int nopen[NCP], nterm[NCP], nbis[NCP];
	int k_close, nbis_total, n_nobis, first_var[2];
	int init_status[2];     // initial children (left, right) after the contraction of the rollout
	double init_lb[2];
	double cpu_us;
};

struct SSRResult { int ok, var, bisectable; };

struct RepResult {      // all the probes of one repetition
	int ok;             // the repetition process ended normally
	L1Result l1[2][2];  // [choice][side]
	L2Result l2[2];     // [choice]
};

static double thread_cpu_us() {
	struct timespec t;
	clock_gettime(CLOCK_THREAD_CPUTIME_ID, &t);
	return t.tv_sec*1e6 + t.tv_nsec/1e3;
}

/* Exactly the steps of Optimizer::contract_and_bound up to (and including) the contractor. */
static int contract_only(Optimizer& o, Cell& c, double ymax) {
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
	return ST_ALIVE;
}

/* Level 2: contract_only, then the steps of contract_and_bound that do not involve the
 * upper bounding: CHANGE event and eps-box test (the cell can no longer be bisected). */
static int contract_roll(Optimizer& o, Cell& c, double ymax) {
	int st = contract_only(o, c, ymax);
	if (st!=ST_ALIVE) return st;
	c.prop.update(BoxEvent(c.box,BoxEvent::CHANGE));
	double mdx = 0;
	for (int j=0; j<o.n+1; j++) if (j!=o.goal_var) mdx = std::max(mdx, c.box[j].diam());
	if ((mdx<=o.eps_x && c.box[o.goal_var].diam()<=o.abs_eps_f) || !c.box.is_bisectable())
		return ST_EPSBOX;
	return ST_ALIVE;
}

/* log of the volume over the variables of the mask; y is clipped to [lb, min(ub,ymax)]. */
static double log_volume(const IntervalVector& b, const vector<int>& mask, int goal, double ymax) {
	double s = 0;
	for (size_t t=0; t<mask.size(); t++) {
		int j = mask[t];
		double w = (j==goal) ? std::min(b[j].ub(), ymax) - b[j].lb() : b[j].diam();
		if (!(w>0)) return -std::numeric_limits<double>::infinity();
		s += std::log(w);
	}
	return s;
}

static double logsumexp(const vector<double>& v) {
	double m = -std::numeric_limits<double>::infinity();
	for (size_t i=0; i<v.size(); i++) m = std::max(m, v[i]);
	if (!std::isfinite(m)) return m;
	double s = 0;
	for (size_t i=0; i<v.size(); i++) s += std::exp(v[i]-m);
	return m + std::log(s);
}

template<class T> static bool read_all(int fd, T& r) {
	size_t got = 0;
	while (got<sizeof(T)) {
		ssize_t n = read(fd, ((char*) &r)+got, sizeof(T)-got);
		if (n<=0) return false;
		got += n;
	}
	return true;
}

class F51Probe : public BisectionProbe {
public:
	F51Probe(Optimizer& o, LSmear& ls, ExtendedSystem& ext_sys, BisectionLog* log, LSmearDualLog* dlog,
			const map<long,PlanEntry>& plan, const string& outprefix, long stop_row, bool no_probe,
			int reps1, int reps2, int K, const char* file, double seed) :
		o(o), ls(ls), ext_sys(ext_sys), log(log), dlog(dlog), plan(plan), stop_row(stop_row), no_probe(no_probe),
		reps1(reps1), reps2(reps2), K(K), file(file), seed(seed),
		nb_boxes(0), nb_mismatch(0), nb_coincide(0), nb_l1(0), nb_l2(0), nb_fail(0) {
		if (!no_probe) {
			fbox = open_out(outprefix+".box.csv");
			fl1 = open_out(outprefix+".l1.csv");
			fl2 = open_out(outprefix+".l2.csv");
			fprintf(fbox, "box_id,row,node,depth,valid,reason,path,dec,chosen,e1,e2,ssr,ssr_bisectable,coincide,"
					"lb_p,yub_p,ymax,loup,nmask,logvol_p,nobis,n_l1,n_l2,fail,cpu_box_s\n");
			fprintf(fl1, "box_id,choice,var,rep,replay,side,status,lb,yub,logvol,cpu_us,split_match\n");
			fprintf(fl2, "box_id,choice,var,rep,replay,ok");
			for (int c=0; c<NCP; c++) fprintf(fl2, ",minlb_%d,nopen_%d,nterm_%d,nbis_%d,logvol_%d", CP[c], CP[c], CP[c], CP[c], CP[c]);
			fprintf(fl2, ",k_close,nbis_total,n_nobis,first_var_L,first_var_R,init_status_L,init_lb_L,init_status_R,init_lb_R,cpu_us\n");
		} else fbox = fl1 = fl2 = NULL;
	}

	void probe(Optimizer& o_, const Cell& parent, const pair<Cell*,Cell*>& children, double ymax) {
		long row = log->nb_rows();     // index of the bisection being recorded
		if (stop_row>=0 && row>stop_row) finish("STOPPED");
		if (no_probe) return;
		map<long,PlanEntry>::const_iterator it = plan.find(row);
		if (it==plan.end()) return;
		const PlanEntry& e = it->second;
		nb_boxes++;
		double t_box = thread_cpu_us();

		int chosen = children.first->bisected_var;
		int path = log->get_path();
		long dec = dlog->nb_decisions()-1;
		const char* reason = "";
		if (parent.id!=e.node) reason = "node";
		else if (chosen!=e.chosen) reason = "chosen";
		else if (path!=BisectionLog::PATH_LSMEAR_LP && path!=BisectionLog::PATH_SSR_NO_LVAR) reason = "path";
		else if (dec!=e.dec) reason = "dec";
		const int goal = o.goal_var;
		const double lb_p = parent.box[goal].lb();
		const double yub_p = parent.box[goal].ub();
		if (reason[0]) {
			nb_mismatch++;
			fprintf(fbox, "%s,%ld,%ld,%u,0,%s,%d,%ld,%d,%d,%d,-1,-1,0,%.17g,%.17g,%.17g,%.17g,0,nan,0,0,0,0,%.6f\n",
					e.box_id.c_str(), row, parent.id, parent.depth, reason, path, dec, chosen, e.e1, e.e2,
					lb_p, yub_p, ymax, o.get_loup(), (thread_cpu_us()-t_box)/1e6);
			return;
		}

		// variables with a finite positive width in the parent (y clipped to [lb, min(ub,ymax)])
		vector<int> mask;
		for (int j=0; j<o.n+1; j++) {
			double w = (j==goal) ? std::min(yub_p, ymax) - lb_p : parent.box[j].diam();
			if (w>0 && std::isfinite(w)) mask.push_back(j);
		}
		const double lv_p = log_volume(parent.box, mask, goal, ymax);

		int e1 = e.e1, e2 = e.e2, ssr = -1, ssr_bis = -1, fail = 0;
		if (e2<0) {
			SSRResult s = run_ssr(parent);
			if (!s.ok) fail++;
			ssr = s.var; ssr_bis = s.bisectable;
			e2 = (s.ok && s.bisectable==1) ? s.var : -1;
		}
		int coincide = (e2>=0 && e1==e2) ? 1 : 0;
		// a choice that cannot be split at the midpoint cannot be probed (counted, never expected)
		int nobis = (e1<0 || e1>o.n || !parent.box[e1].is_bisectable()
				|| (e2>=0 && (e2>o.n || !parent.box[e2].is_bisectable()))) ? 1 : 0;
		int n1 = 0, n2 = 0;
		if (e2>=0 && !coincide && !nobis) {
			int ch[2] = { e1, e2 };
			// One "repetition process" per repetition: it calls RNG::srand(s_r) once (rep r>0; rep 0 keeps
			// the exact state of the search) and its own copies run the probes of that repetition, so they
			// all start from the same seeded state (RNG::srand(s) costs O(s), see ibex_Random.cpp).
			// Level 1: 2 choices x 2 sides for every rep < reps1; level 2: 2 choices for every rep < reps2.
			// det1/det2: the repetitions 0 and 1 are run again by a new repetition process (state and reseed).
			int nrun = reps1 + ((e.det1 || e.det2) ? 2 : 0);
			for (int r=0; r<nrun; r++) {
				int replay = (r>=reps1) ? 1 : 0, rep = replay ? r-reps1 : r;
				bool do1 = !replay || e.det1, do2 = replay ? (e.det2!=0) : (rep<reps2);
				RepResult rr = run_rep(parent, children, ymax, ch, chosen, rep>0 ? e.seeds[rep-1] : -1, do1, do2, mask);
				if (!rr.ok) fail++;
				if (do1) for (int c=0; c<2; c++) for (int side=0; side<2; side++) {
					const L1Result& res = rr.l1[c][side];
					n1++; nb_l1++;
					if (res.status==ST_FAILED) { fail++; nb_fail++; }
					fprintf(fl1, "%s,%d,%d,%d,%d,%d,%d,%.17g,%.17g,%.17g,%.3f,%d\n", e.box_id.c_str(), c+1, ch[c],
							rep, replay, side, res.status, res.lb, res.yub, res.logvol, res.cpu_us, res.split_match);
				}
				if (do2) for (int c=0; c<2; c++) {
					const L2Result& res = rr.l2[c];
					n2++; nb_l2++;
					if (!res.ok) { fail++; nb_fail++; }
					fprintf(fl2, "%s,%d,%d,%d,%d,%d", e.box_id.c_str(), c+1, ch[c], rep, replay, res.ok);
					for (int k=0; k<NCP; k++)
						fprintf(fl2, ",%.17g,%d,%d,%d,%.17g", res.minlb[k], res.nopen[k], res.nterm[k], res.nbis[k], res.logvol[k]);
					fprintf(fl2, ",%d,%d,%d,%d,%d,%d,%.17g,%d,%.17g,%.3f\n", res.k_close, res.nbis_total, res.n_nobis,
							res.first_var[0], res.first_var[1], res.init_status[0], res.init_lb[0],
							res.init_status[1], res.init_lb[1], res.cpu_us);
				}
			}
		}
		if (coincide) nb_coincide++;
		fprintf(fbox, "%s,%ld,%ld,%u,1,,%d,%ld,%d,%d,%d,%d,%d,%d,%.17g,%.17g,%.17g,%.17g,%zu,%.17g,%d,%d,%d,%d,%.6f\n",
				e.box_id.c_str(), row, parent.id, parent.depth, path, dec, chosen, e1, e2, ssr, ssr_bis, coincide,
				lb_p, yub_p, ymax, o.get_loup(), mask.size(), lv_p, nobis, n1, n2, fail, (thread_cpu_us()-t_box)/1e6);
	}

	/* end of the replay: flush and close everything, print the RESULT line, leave (no destructor). */
	void finish(const char* why) {
		print_result(why);
		close_all();
		fflush(stdout);
		_exit(0);
	}

	void print_result(const char* why) {
		printf("RESULT\tfile=%s\tseed=%.17g\tstatus=%s\tstop_row=%ld\tlog_rows=%ld\tdual_decisions=%ld"
				"\tprobe_plan=%zu\tprobe_boxes=%ld\tprobe_mismatch=%ld\tprobe_coincide=%ld\tprobe_l1=%ld\tprobe_l2=%ld\tprobe_failures=%ld\tno_probe=%d\n",
				file, seed, why, stop_row, log->nb_rows(), dlog->nb_decisions(),
				plan.size(), nb_boxes, nb_mismatch, nb_coincide, nb_l1, nb_l2, nb_fail, no_probe?1:0);
	}

	void close_all() {
		if (fbox) { fclose(fbox); fclose(fl1); fclose(fl2); fbox = fl1 = fl2 = NULL; }
		delete log;  // flushes the E1 file
		delete dlog; // flushes the dual-log files
	}

	long nb_boxes, nb_mismatch, nb_coincide, nb_l1, nb_l2, nb_fail;

private:
	static FILE* open_out(const string& p) {
		FILE* f = fopen(p.c_str(), "w");
		if (!f) ibex_error("[f51_run] cannot open an output file");
		return f;
	}

	/* Common start of every copy. Nothing it does may reach the files of the search: the loggers
	 * are disconnected, and every inherited descriptor except the pipe and stderr is redirected to
	 * /dev/null, so that even an exit() that flushes the inherited stdio buffers writes nowhere. */
	void child_start(int rng_seed, int keep_fd) {
		int dn = open("/dev/null", O_WRONLY);
		long maxfd = sysconf(_SC_OPEN_MAX);
		if (maxfd<0 || maxfd>4096) maxfd = 4096;
		for (int fd=0; fd<maxfd; fd++)
			if (fd!=keep_fd && fd!=2 && fd!=dn && fcntl(fd, F_GETFD)!=-1) dup2(dn, fd);
		o.set_bisection_log(NULL);
		ls.set_dual_log(NULL);
		// rep 0 (rng_seed<0): the random state is the exact state of the search (the default cell buffer,
		// CellBeamSearch over CellHeap, draws no random number between the bisection and the contraction of
		// the children); rep r>0: RNG::srand(s_r).
		if (rng_seed>=0) RNG::srand(rng_seed);
	}

	SSRResult run_ssr(const Cell& parent) {
		SSRResult res; res.ok = 0; res.var = -1; res.bisectable = -1;
		int fd[2];
		if (pipe(fd)!=0) return res;
		pid_t pid = fork();
		if (pid<0) { close(fd[0]); close(fd[1]); return res; }
		if (pid==0) {
			close(fd[0]);
			child_start(-1, fd[1]);   // SSR uses no random number
			SSRResult cr; cr.ok = 1; cr.var = -1; cr.bisectable = -1;
			try {
			// same construction as LSmear in DefaultOptimizerConfig::get_bsc (extended system, eps_x,
			// OptimLargestFirst): SmearFunction::choose_var computes the same Jacobian on the same box,
			// then SmearSumRelative::var_to_bisect, like LSmear's fallback
			OptimLargestFirst lf(ext_sys.goal_var(), true, o.eps_x, DefaultOptimizerConfig::default_bisect_ratio);
			SmearSumRelative ssr(ext_sys, o.eps_x, lf);
			IntervalMatrix J(ext_sys.f_ctrs.image_dim(), ext_sys.nb_var);
			ext_sys.f_ctrs.jacobian(parent.box, J);
			BisectionPoint bp = ssr.choose_var(parent);   // sets _goal_to_consider, then SSR (LF fallback)
			int v = ssr.var_to_bisect(J, parent.box);     // the SSR variable itself
			cr.var = v;
			cr.bisectable = (v>=0 && parent.box[v].is_bisectable() && (int) bp.var==v) ? 1 : 0;
			} catch (...) { _exit(3); }
			ssize_t w = write(fd[1], &cr, sizeof(cr));
			_exit(w==(ssize_t) sizeof(cr) ? 0 : 1);
		}
		close(fd[1]);
		SSRResult cr;
		bool ok = read_all(fd[0], cr);
		close(fd[0]);
		int wst = 0;
		waitpid(pid, &wst, 0);
		if (ok && WIFEXITED(wst) && WEXITSTATUS(wst)==0) res = cr;
		return res;
	}

	/* Repetition process: sets the random state once (rng_seed>=0: RNG::srand; <0: state of the search
	 * kept), then runs the probes of this repetition in its own copies (run_l1/run_l2 with rng_seed<0:
	 * they inherit that state) and sends all the results. */
	RepResult run_rep(const Cell& parent, const pair<Cell*,Cell*>& children, double ymax, const int ch[2], int chosen,
			int rng_seed, bool do1, bool do2, const vector<int>& mask) {
		RepResult res;
		memset(&res, 0, sizeof(res));
		res.ok = 0;
		for (int c=0; c<2; c++) {
			for (int side=0; side<2; side++) {
				L1Result& r = res.l1[c][side];
				r.status = ST_FAILED; r.split_match = -1; r.lb = r.yub = r.logvol = r.cpu_us = NAN;
			}
			res.l2[c].ok = 0;
			res.l2[c].init_status[0] = res.l2[c].init_status[1] = ST_FAILED;
		}
		int fd[2];
		if (pipe(fd)!=0) return res;
		pid_t pid = fork();
		if (pid<0) { close(fd[0]); close(fd[1]); return res; }
		if (pid==0) {
			close(fd[0]);
			child_start(rng_seed, fd[1]);
			RepResult cr = res;
			try {
				if (do1) for (int c=0; c<2; c++) for (int side=0; side<2; side++)
					cr.l1[c][side] = run_l1(parent, children, ymax, ch[c], chosen, side, -1, mask);
				if (do2) for (int c=0; c<2; c++)
					cr.l2[c] = run_l2(parent, ymax, ch[c], -1, mask);
				cr.ok = 1;
			} catch (...) { _exit(3); }
			ssize_t w = write(fd[1], &cr, sizeof(cr));
			_exit(w==(ssize_t) sizeof(cr) ? 0 : 1);
		}
		close(fd[1]);
		RepResult cr;
		bool ok = read_all(fd[0], cr);
		close(fd[0]);
		int wst = 0;
		waitpid(pid, &wst, 0);
		if (ok && WIFEXITED(wst) && WEXITSTATUS(wst)==0) res = cr;
		return res;
	}

	L1Result run_l1(const Cell& parent, const pair<Cell*,Cell*>& children, double ymax, int v, int chosen,
			int side, int rng_seed, const vector<int>& mask) {
		L1Result res;
		res.status = ST_FAILED; res.split_match = -1; res.lb = NAN; res.yub = NAN; res.logvol = NAN; res.cpu_us = NAN;
		int fd[2];
		if (pipe(fd)!=0) return res;
		pid_t pid = fork();
		if (pid<0) { close(fd[0]); close(fd[1]); return res; }
		if (pid==0) {
			// ------------------ copy of the process: may modify anything ------------------
			close(fd[0]);
			child_start(rng_seed, fd[1]);
			L1Result cr = res;
			try {
			pair<Cell*,Cell*> cc = parent.bisect(BisectionPoint(v, DefaultOptimizerConfig::default_bisect_ratio, true));
			if (v==chosen)
				cr.split_match = (cc.first->box==children.first->box && cc.second->box==children.second->box) ? 1 : 0;
			Cell& c = side==0 ? *cc.first : *cc.second;
			double t0 = thread_cpu_us();
			cr.status = contract_only(o, c, ymax);
			cr.cpu_us = thread_cpu_us() - t0;
			if (cr.status==ST_ALIVE) {
				cr.lb = c.box[o.goal_var].lb();
				cr.yub = c.box[o.goal_var].ub();
				cr.logvol = log_volume(c.box, mask, o.goal_var, ymax);
			}
			} catch (...) { _exit(3); }
			ssize_t w = write(fd[1], &cr, sizeof(cr));
			_exit(w==(ssize_t) sizeof(cr) ? 0 : 1);   // _exit: no destructor, no stdio flush
		}
		// ------------------ main process: only waits and reads ------------------
		close(fd[1]);
		L1Result cr;
		bool ok = read_all(fd[0], cr);
		close(fd[0]);
		int wst = 0;
		waitpid(pid, &wst, 0);
		if (ok && WIFEXITED(wst) && WEXITSTATUS(wst)==0) res = cr;
		return res;
	}

	struct Open { Cell* c; double lb, lv; long seq; int origin; };

	L2Result run_l2(const Cell& parent, double ymax, int v, int rng_seed, const vector<int>& mask) {
		L2Result res;
		memset(&res, 0, sizeof(res));
		res.ok = 0;
		res.init_status[0] = res.init_status[1] = ST_FAILED;
		int fd[2];
		if (pipe(fd)!=0) return res;
		pid_t pid = fork();
		if (pid<0) { close(fd[0]); close(fd[1]); return res; }
		if (pid==0) {
			close(fd[0]);
			child_start(rng_seed, fd[1]);
			L2Result cr;
			memset(&cr, 0, sizeof(cr));
			try {
			cr.k_close = -1; cr.first_var[0] = cr.first_var[1] = -2;   // -2: initial child never bisected
			cr.init_lb[0] = cr.init_lb[1] = NAN;
			const int goal = o.goal_var;
			double t0 = thread_cpu_us();
			vector<Open> open;
			vector<double> term_lb, term_lv;       // eps boxes: not bisected, still bound the minimum
			long seq = 0;
			pair<Cell*,Cell*> cc = parent.bisect(BisectionPoint(v, DefaultOptimizerConfig::default_bisect_ratio, true));
			Cell* init[2] = { cc.first, cc.second };
			for (int s=0; s<2; s++) {
				int st = contract_roll(o, *init[s], ymax);
				cr.init_status[s] = st;
				if (st==ST_ALIVE || st==ST_EPSBOX) cr.init_lb[s] = init[s]->box[goal].lb();
				if (st==ST_ALIVE) {
					Open x = { init[s], init[s]->box[goal].lb(), log_volume(init[s]->box, mask, goal, ymax), seq++, s };
					open.push_back(x);
				} else if (st==ST_EPSBOX) {
					term_lb.push_back(init[s]->box[goal].lb());
					term_lv.push_back(log_volume(init[s]->box, mask, goal, ymax));
				}
			}
			int nbis = 0, cpi = 0;
			while (true) {
				// record the checkpoints reached (also when the heap is exhausted: the state stays)
				while (cpi<NCP && (CP[cpi]==nbis || open.empty())) {
					double m = std::numeric_limits<double>::infinity();
					vector<double> lvs(term_lv);
					for (size_t i=0; i<open.size(); i++) { m = std::min(m, open[i].lb); lvs.push_back(open[i].lv); }
					for (size_t i=0; i<term_lb.size(); i++) m = std::min(m, term_lb[i]);
					cr.minlb[cpi] = m; cr.nopen[cpi] = (int) open.size(); cr.nterm[cpi] = (int) term_lb.size();
					cr.nbis[cpi] = nbis; cr.logvol[cpi] = logsumexp(lvs);
					cpi++;
				}
				if (cpi>=NCP || open.empty() || nbis>=K) break;
				size_t b = 0;
				for (size_t i=1; i<open.size(); i++)
					if (open[i].lb<open[b].lb || (open[i].lb==open[b].lb && open[i].seq<open[b].seq)) b = i;
				Open x = open[b];
				open.erase(open.begin()+b);
				pair<Cell*,Cell*> nc;
				try {
					nc = o.bsc.bisect(*x.c);
				} catch (NoBisectableVariableException&) {
					cr.n_nobis++;
					term_lb.push_back(x.lb); term_lv.push_back(x.lv);
					continue;
				}
				nbis++;
				if (x.origin>=0) cr.first_var[x.origin] = nc.first->bisected_var;
				Cell* ch2[2] = { nc.first, nc.second };
				for (int s=0; s<2; s++) {
					int st = contract_roll(o, *ch2[s], ymax);
					if (st==ST_ALIVE) {
						Open y = { ch2[s], ch2[s]->box[goal].lb(), log_volume(ch2[s]->box, mask, goal, ymax), seq++, -1 };
						open.push_back(y);
					} else if (st==ST_EPSBOX) {
						term_lb.push_back(ch2[s]->box[goal].lb());
						term_lv.push_back(log_volume(ch2[s]->box, mask, goal, ymax));
					}
				}
				if (open.empty() && term_lb.empty() && cr.k_close<0) cr.k_close = nbis;
			}
			if (open.empty() && term_lb.empty() && cr.k_close<0) cr.k_close = nbis;
			cr.nbis_total = nbis;
			cr.cpu_us = thread_cpu_us() - t0;
			cr.ok = 1;
			} catch (...) { _exit(3); }
			ssize_t w = write(fd[1], &cr, sizeof(cr));
			_exit(w==(ssize_t) sizeof(cr) ? 0 : 1);
		}
		close(fd[1]);
		L2Result cr;
		bool ok = read_all(fd[0], cr);
		close(fd[0]);
		int wst = 0;
		waitpid(pid, &wst, 0);
		if (ok && WIFEXITED(wst) && WEXITSTATUS(wst)==0) res = cr;
		return res;
	}

	Optimizer& o;
	LSmear& ls;
	ExtendedSystem& ext_sys;
	BisectionLog* log;
	LSmearDualLog* dlog;
	const map<long,PlanEntry>& plan;
	long stop_row;
	bool no_probe;
	int reps1, reps2, K;
	const char* file;
	double seed;
	FILE *fbox, *fl1, *fl2;
};

/* DefaultOptimizerConfig with a public accessor to the extended system it has already built
 * (the one LSmear and the contractors use). Nothing is overridden: same behaviour. */
class F51Config : public DefaultOptimizerConfig {
public:
	F51Config(const System& sys) : DefaultOptimizerConfig(sys) { }
	ExtendedSystem& ext_sys() { return get_ext_sys(); }
};

static vector<string> split(const string& s, char sep) {
	vector<string> v; string tok; stringstream ss(s);
	while (getline(ss, tok, sep)) v.push_back(tok);
	return v;
}

// run_plan.csv: box_id,row,node,dec,chosen,e1,e2,stratum,det1,det2,seeds (seeds of reps 1..7, ';')
static map<long,PlanEntry> read_plan(const char* planfile) {
	map<long,PlanEntry> plan;
	FILE* f = fopen(planfile, "r");
	if (!f) ibex_error("[f51_run] cannot open the plan");
	char buf[8192];
	bool header = true;
	while (fgets(buf, sizeof(buf), f)) {
		if (header) { header = false; continue; }
		string line(buf);
		while (!line.empty() && (line[line.size()-1]=='\n' || line[line.size()-1]=='\r')) line.erase(line.size()-1);
		vector<string> t = split(line, ',');
		if (t.size()<11) ibex_error("[f51_run] bad plan line");
		PlanEntry e;
		e.box_id = t[0]; e.row = atol(t[1].c_str()); e.node = atol(t[2].c_str()); e.dec = atol(t[3].c_str());
		e.chosen = atoi(t[4].c_str()); e.e1 = atoi(t[5].c_str()); e.e2 = atoi(t[6].c_str());
		e.stratum = t[7][0]; e.det1 = atoi(t[8].c_str()); e.det2 = atoi(t[9].c_str());
		vector<string> s = split(t[10], ';');
		for (size_t i=0; i<s.size(); i++) e.seeds.push_back(atoi(s[i].c_str()));
		if (e.seeds.size()<7) ibex_error("[f51_run] the plan needs 7 repetition seeds");
		if (plan.count(e.row)) ibex_error("[f51_run] duplicate plan row");
		plan[e.row] = e;
	}
	fclose(f);
	return plan;
}

int main(int argc, char** argv) {
	if (argc<2) {
		fprintf(stderr, "usage: %s <file.bch> [--seed S] [--timeout T] [--v2] [--log e1.csv] [--dual-log prefix ...]"
				" [--plan run_plan.csv --out prefix --stop-row R [--no-probe] [--reps1 8] [--reps2 4] [--K 16]]\n", argv[0]);
		return 1;
	}
	const char* filename = argv[1];
	double seed = DefaultOptimizerConfig::default_random_seed;
	double timeout = -1;
	const char* logfile = NULL;
	const char* dualprefix = NULL;
	const char* planfile = NULL;
	const char* outprefix = NULL;
	long var_every=10, var_first=100, raw_every=1000, raw_first=5;
	long stop_row = -1;
	bool v2 = false, no_probe = false;
	int reps1 = 8, reps2 = 4, K = 16;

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
		else if (strcmp(argv[i],"--plan")==0 && i+1<argc) planfile = argv[++i];
		else if (strcmp(argv[i],"--out")==0 && i+1<argc) outprefix = argv[++i];
		else if (strcmp(argv[i],"--stop-row")==0 && i+1<argc) stop_row = atol(argv[++i]);
		else if (strcmp(argv[i],"--no-probe")==0) no_probe = true;
		else if (strcmp(argv[i],"--reps1")==0 && i+1<argc) reps1 = atoi(argv[++i]);
		else if (strcmp(argv[i],"--reps2")==0 && i+1<argc) reps2 = atoi(argv[++i]);
		else if (strcmp(argv[i],"--K")==0 && i+1<argc) K = atoi(argv[++i]);
		else { fprintf(stderr, "unknown option %s\n", argv[i]); return 1; }
	}
	if (planfile && (!logfile || !dualprefix || !outprefix || stop_row<0 || timeout>0)) {
		fprintf(stderr, "--plan requires --log, --dual-log, --out and --stop-row, and no --timeout\n");
		return 1;
	}
	if (reps1<2 || reps1>8 || reps2<2 || reps2>reps1 || K<0 || K>CP[NCP-1]) {
		fprintf(stderr, "reps1 must be in 2..8, reps2 in 2..reps1 and K in 0..%d\n", CP[NCP-1]);
		return 1;
	}

	// --- same steps as src/bin/ibexopt.cpp and experiments/lsmear_f4/f4_run.cpp ---
	System sys(filename, ExprNode::default_simpl_level);
	if (!sys.goal) { fprintf(stderr, "no goal in %s\n", filename); return 1; }

	F51Config config(sys);
	config.set_random_seed(seed);   // like ibexopt --random-seed (calls RNG::srand)
	if (timeout>0) config.set_timeout(timeout);

	Optimizer o(config);

	LSmear* ls = dynamic_cast<LSmear*>(&o.bsc);
	if (!ls) { fprintf(stderr, "the bisector is not LSmear\n"); return 1; }

	ls->set_keep_goal_row(false);  // C1 off in every arm
	ls->set_canonical_v2(v2);      // V2 (default false = original LSmear, V1)
	ls->set_v2_noise_floor(false); // V2-N is not part of F5-1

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

	map<long,PlanEntry> plan;
	F51Probe* probe = NULL;
	if (planfile) {
		plan = read_plan(planfile);
		for (map<long,PlanEntry>::const_iterator it=plan.begin(); it!=plan.end(); ++it)
			dlog->force_var_rows(it->second.dec);   // passive: only which per-variable rows are written
		probe = new F51Probe(o, *ls, config.ext_sys(), log, dlog, plan, outprefix, stop_row, no_probe,
				reps1, reps2, K, filename, seed);
		o.bisection_probe = probe;   // observer only (see F51Probe)
	}

	fflush(stdout); // nothing pending in stdio before any fork

	Optimizer::Status st = o.optimize(sys.box);

	if (probe) {               // the search ended before the stop row
		probe->finish(status_name(st));
		return 0;              // not reached
	}

	double gap = o.get_loup() - o.get_uplo();

	// identical to f4_run (I2), with v2n=0
	printf("RESULT\tfile=%s\tseed=%.17g\ttimeout=%.17g\tv2=%d\tv2n=%d\tstatus=%s\tnb_cells=%zu\ttime=%.6f"
			"\tuplo=%.17g\tloup=%.17g\tgap=%.17g\trel_prec=%.17g\tabs_prec=%.17g\tnvar=%d\tnctr=%d",
			filename, seed, timeout, v2?1:0, 0, status_name(st), o.get_nb_cells(), o.get_time(),
			o.get_uplo(), o.get_loup(), gap, o.get_obj_rel_prec(), o.get_obj_abs_prec(),
			sys.nb_var, sys.nb_ctr);
	printf("\tlsm_vtb=%ld\tlsm_getdual=%ld\tlsm_goal_skips=%ld\tlsm_lp_used=%ld",
			ls->nb_var_to_bisect, ls->nb_getdual, ls->nb_goal_row_skips, ls->nb_lp_decisions);
	printf("\tlsm_goal_kept_c1=%ld\tlsm_v2_rc_fail=%ld", ls->nb_goal_row_kept_c1, ls->nb_v2_rc_fail);
	printf("\tlsm_v2n_act=%ld\tlsm_v2n_win=%ld\tlsm_v2n_y=%ld", ls->nb_v2n_act, ls->nb_v2n_win, ls->nb_v2n_y);
	const IntervalVector& p = o.get_loup_point();
	printf("\tloup_point=");
	if (p.is_empty()) printf("empty");
	else for (int i=0; i<p.size(); i++) printf("%s[%.17g,%.17g]", i? ";":"", p[i].lb(), p[i].ub());
	if (log) {
		printf("\tlog_rows=%ld\tlog_no_bisectable=%ld", log->nb_rows(), log->nb_no_bisectable());
		delete log;
	}
	if (dlog) {
		printf("\tdual_decisions=%ld", dlog->nb_decisions());
		delete dlog;
	}
	printf("\n");
	return 0;
}
