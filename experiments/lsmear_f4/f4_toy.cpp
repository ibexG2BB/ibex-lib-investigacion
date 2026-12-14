//============================================================================
// F4 small hand-computable examples of V2-N (branch exp/lsmear-f4, PREREG_F4.md
// section 4, test T). Nothing here is used by the optimizer.
//
//   f4_toy <file.bch> <y_lb> <y_ub> <log_prefix>
//
// Takes the box of the file, with the goal variable y forced to [y_lb, y_ub], and
// calls LSmear::var_to_bisect on that box with three bisectors built exactly like
// DefaultOptimizerConfig does (LSmear + OptimLargestFirst, eps_x = 0):
//   V1   original LSmear
//   V2   set_canonical_v2(true)                       (F3)
//   V2-N set_canonical_v2(true) + set_v2_noise_floor(true)   (F4)
// Prints the LSmear LP, its duals and reduced costs, and for each variable
//   w, V2 = w*mag(pi_row + r + sum_i d_i J_ij), S, eps = (2m+R+10)*u*w*S, V2/eps,
// computed here independently of LSmear, then the choice, the decision path and
// the V2-N counters of each arm. The V2-N bisector also writes the passive dual log
// <log_prefix>.{dec,var,raw,v2n,v2nvar} and the E1 log <log_prefix>.<arm>.e1.csv.
//============================================================================

#include "ibex.h"

#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <string>
#include <vector>

using namespace ibex;

static const char* path_name(int p) {
	switch (p) {
	case BisectionLog::PATH_LSMEAR_LP:     return "LSMEAR_LP (1)";
	case BisectionLog::PATH_SSR_UNBOUNDED: return "SSR_UNBOUNDED (2)";
	case BisectionLog::PATH_SSR_LP_FAIL:   return "SSR_LP_FAIL (3)";
	case BisectionLog::PATH_SSR_NO_LVAR:   return "SSR_NO_LVAR (4)";
	case BisectionLog::PATH_LSMEAR_LP_V2N: return "LSMEAR_LP_V2N (8)";
	default:                               return "other";
	}
}

static std::string vname(int j, int y) {
	if (j==y) return "y";
	if (j<0) return "-1";
	char b[16]; snprintf(b, sizeof(b), "x%d", j+1); return b;
}

static void print_lp(const LPSolver& lp, int y) {
	int n=lp.nb_vars();
	printf("  LP: minimize ");
	for (int j=0; j<n; j++) if (lp.cost(j)!=0) printf("%+g*%s ", lp.cost(j), vname(j,y).c_str());
	printf("\n");
	for (int r=0; r<lp.nb_rows(); r++) {
		Vector row=lp.row(r);
		printf("  row %d: %s%.17g <= ", r, r<n? "(bound) " : "", lp.lhs(r));
		bool first=true;
		for (int j=0; j<n; j++) if (row[j]!=0) { printf("%s%.17g*%s", first? "":" + ", row[j], vname(j,y).c_str()); first=false; }
		printf(" <= %.17g\n", lp.rhs(r));
	}
	for (int j=0; j<n; j++) printf("  column bound: %.17g <= %s <= %.17g\n", lp.bounds(j).lb(), vname(j,y).c_str(), lp.bounds(j).ub());
}

int main(int argc, char** argv) {
	if (argc<5) {
		fprintf(stderr, "usage: %s <file.bch> <y_lb> <y_ub> <log_prefix>\n", argv[0]);
		return 1;
	}
	const std::string prefix = argv[4];
	System sys(argv[1]);
	ExtendedSystem ext(sys, NormalizedSystem::default_eps_h);
	const int n=ext.nb_var, m=ext.f_ctrs.image_dim(), y=ext.goal_var();

	IntervalVector box(ext.box);
	box[y]=Interval(atof(argv[2]), atof(argv[3]));
	printf("== F4 toy: %s\nbox:", argv[1]);
	for (int j=0; j<n; j++) printf(" %s=[%.17g,%.17g] (w=%.6g)", vname(j,y).c_str(), box[j].lb(), box[j].ub(), box[j].diam());
	printf("\nn=%d (with y), m=%d (constraints of the extended system, goal row first)\n", n, m);

	IntervalMatrix J(m, n), J2(m, n);
	ext.f_ctrs.jacobian(box, J);
	IntervalVector box2(IntervalVector(box.mid()).inflate(1e-8));
	box2 &= box;
	ext.f_ctrs.jacobian(box2, J2);
	for (int i=0; i<m; i++)
		for (int j=0; j<n; j++)
			printf("  J[%d][%s] on box = [%.17g, %.17g]   a = mid(J2) = %.17g\n", i, vname(j,y).c_str(),
					J[i][j].lb(), J[i][j].ub(), J2[i][j].mid());

	const char* arm[3] = { "V1", "V2", "V2N" };
	for (int a=0; a<3; a++) {
		OptimLargestFirst lf(y, true, OptimizerConfig::default_eps_x, DefaultOptimizerConfig::default_bisect_ratio);
		LSmear ls(ext, OptimizerConfig::default_eps_x, lf);
		ls.set_canonical_v2(a>=1);
		ls.set_v2_noise_floor(a==2);
		BisectionLog blog(prefix + "." + arm[a] + ".e1.csv");
		ls.set_bisection_log(&blog);
		LSmearDualLog* dlog = (a==2) ? new LSmearDualLog(prefix) : NULL;
		if (dlog) ls.set_dual_log(dlog);

		blog.begin_decision();
		IntervalMatrix Jc(J);
		int v = ls.var_to_bisect(Jc, box);
		printf("\n[%s] var_to_bisect -> %s   path %s   counters: v2n_act=%ld v2n_win=%ld v2n_y=%ld v2_rc_fail=%ld lp_decisions=%ld\n",
				arm[a], vname(v,y).c_str(), path_name(blog.get_path()), ls.nb_v2n_act, ls.nb_v2n_win, ls.nb_v2n_y,
				ls.nb_v2_rc_fail, ls.nb_lp_decisions);

		if (a==2) {
			LPSolver& lp = *ls.mylinearsolver;
			print_lp(lp, y);
			const int R = lp.nb_rows();
			if (R != n+m) { printf("  (R=%d != n+m: this toy expects one LP row per constraint)\n", R); delete dlog; return 1; }
			Vector pi=lp.not_proved_dual_sol(), c=lp.cost(), x=lp.not_proved_primal_sol(), rc(n);
			bool rc_ok = lp.not_proved_reduced_costs(rc);
			printf("  LP minimum = %.17g   (y_ok = LP min > y.lb: %d)   rc read: %d\n", lp.minimum().mid(),
					lp.minimum().mid() > box[y].lb() ? 1 : 0, rc_ok ? 1 : 0);
			printf("  primal x*:"); for (int j=0; j<n; j++) printf(" %s=%.17g", vname(j,y).c_str(), x[j]); printf("\n");
			printf("  row duals pi:"); for (int r=0; r<R; r++) printf(" %.17g", pi[r]); printf("\n");
			printf("  reduced costs r:"); for (int j=0; j<n; j++) printf(" %.17g", rc[j]); printf("\n");

			const double u = std::ldexp(1.0, -53);
			const double K = (2.0*m + R + 10) * u;
			printf("  eps_j = (2m+R+10) u w_j S_j with 2m+R+10 = %d, (2m+R+10)u = %.6g\n", 2*m+R+10, K);
			printf("  %-3s %12s %14s %14s %14s %12s %14s %14s\n", "var", "w", "V2", "S", "eps", "V2/eps", "E1 bound", "rho/(uS)");
			for (int j=0; j<n; j++) {
				const double w = box[j].diam();
				Interval s = Interval(pi[j]) + rc[j];                 // same operations as LSmear (V2)
				for (int i=0; i<m; i++) s += pi[n+i] * J[i][j];       // one row per constraint: d_i = pi[n+i]
				s *= w;
				double S = std::fabs(c[j]); S += std::fabs(pi[j]); S += std::fabs(rc[j]);
				for (int i=0; i<m; i++) S += std::fabs(pi[n+i]) * J[i][j].mag();
				const double eps = (K*w)*S;
				const double e1 = 2.0*(m+4)*u*w*S;                     // proven bound of our rounding (E1)
				double rho = c[j] - pi[j] - rc[j];
				for (int i=0; i<m; i++) rho -= pi[n+i] * lp.row(n+i)[j];
				printf("  %-3s %12.6g %14.6g %14.6g %14.6g %12.4g %14.6g %14.4g\n", vname(j,y).c_str(), w, s.mag(), S, eps,
						eps>0 ? s.mag()/eps : NAN, e1, S>0 ? std::fabs(rho)/(u*S) : NAN);
			}
		}
		delete dlog; // flushes the passive files
	}

	// the passive V2-N row written by the dual log of the V2-N bisector
	FILE* f = fopen((prefix + ".v2n.csv").c_str(), "r");
	if (f) {
		char line[4096];
		printf("\npassive %s.v2n.csv:\n", prefix.c_str());
		while (fgets(line, sizeof(line), f)) printf("  %s", line);
		fclose(f);
	}
	return 0;
}
