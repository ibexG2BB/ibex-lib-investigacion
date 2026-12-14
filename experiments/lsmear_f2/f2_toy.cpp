//============================================================================
// F2 small controlled examples (branch exp/lsmear-f2). Nothing here is used by
// the optimizer: it only builds the LSmear LP of a box and prints it.
//
//   f2_toy split  <d2_split.bch> <y_lb> <y_ub>
//       F2a: the LSmear LP at the root box (y forced to [y_lb,y_ub]), its duals,
//       reduced costs, and the scores V0..V3; then the SAME LP solved with three
//       equivalent representations of the bounds (rows+columns as in LSmear,
//       rows only, columns only) and the original LSmear score of each.
//   f2_toy audit  <file.bch> ...
//       F2b: goal row of the Jacobian at the root box and at the midpoint box,
//       and the value of goal_to_consider() for each (true = row kept).
//   f2_toy c1     <c1_minimax.bch>        (only if compiled with -DF2_C1)
//       F2b: LSmear LP at the root, without and with C1.
//============================================================================

#include "ibex.h"

#include <cstdio>
#include <cstring>
#include <cmath>
#include <string>
#include <vector>
#include <sstream>

using namespace ibex;

// exposes the protected SmearFunction::goal_to_consider (read-only use)
class ToyLSmear : public LSmear {
public:
	ToyLSmear(ExtendedSystem& sys, double prec) : LSmear(sys, prec) { }
	bool gtc(const IntervalMatrix& J, int i) const { return goal_to_consider(J, i); }
	int  gctr() const { return goal_ctr(); }
};

static void print_vec(const char* name, const Vector& v) {
	printf("%s = (", name);
	for (int i=0; i<v.size(); i++) printf("%s%.6g", i?", ":"", v[i]);
	printf(")\n");
}

static void print_lp(const LPSolver& lp, const char** names) {
	int n=lp.nb_vars();
	printf("  LP: minimize ");
	for (int j=0; j<n; j++) if (lp.cost(j)!=0) printf("%+g*%s ", lp.cost(j), names[j]);
	printf("\n");
	for (int r=0; r<lp.nb_rows(); r++) {
		Vector row=lp.row(r);
		printf("  row %d: %s%.6g <= ", r, r<n? "(bound) " : "", lp.lhs(r));
		bool first=true;
		for (int j=0; j<n; j++) if (row[j]!=0) { printf("%s%.6g*%s", first? "":" + ", row[j], names[j]); first=false; }
		printf(" <= %.6g\n", lp.rhs(r));
	}
	for (int j=0; j<n; j++) printf("  column bound: %.6g <= %s <= %.6g\n", lp.bounds(j).lb(), names[j], lp.bounds(j).ub());
}

// LSmear score of variable j for a given split t of its bound multiplier
static double lsmear_score(double t, const IntervalMatrix& J, const Vector& cdual, int n, int m, int j, double w) {
	Interval s=t;
	for (int i=0; i<m; i++) s += cdual[i]*J[i][j];
	s*=w;
	return s.mag();
}

/*------------------------------------------------------------------------*/
static int toy_split(const char* file, double ylb, double yub) {
	System sys(file);
	ExtendedSystem ext(sys, NormalizedSystem::default_eps_h);
	ToyLSmear ls(ext, OptimizerConfig::default_eps_x);
	int n=ext.nb_var, m=ext.f_ctrs.image_dim(), y=ext.goal_var();
	const char* names[3] = { "x1", "x2", "y" };
	if (n!=3) { fprintf(stderr, "expects 2 variables\n"); return 1; }

	IntervalVector box(ext.box);
	box[y]=Interval(ylb,yub);
	printf("== F2a split example: %s\n", file);
	printf("box: x1=[%g,%g] x2=[%g,%g] y=[%g,%g]\n", box[0].lb(), box[0].ub(), box[1].lb(), box[1].ub(), box[y].lb(), box[y].ub());

	// interval Jacobian on the box (used by the score) and at the midpoint (used by the LP, LSMEAR_MG)
	IntervalMatrix J(m, n), J2(m, n);
	ext.f_ctrs.jacobian(box, J);
	IntervalVector box2(IntervalVector(box.mid()).inflate(1e-8));
	box2 &= box;
	ext.f_ctrs.jacobian(box2, J2);
	printf("constraint 0 = goal row (goal(x) - y), constraint 1 = 1 - x1*x2\n");
	for (int i=0; i<m; i++)
		for (int j=0; j<n; j++)
			printf("  J[%d][%s] on box = [%g,%g]   a = mid(J2) = %.9g\n", i, names[j], J[i][j].lb(), J[i][j].ub(), J2[i][j].mid());

	Vector dual(n+m);
	LPSolver::Status st = ls.getdual(J2, box, dual);
	printf("getdual status: %s\n", st==LPSolver::Status::Optimal? "Optimal" : "not Optimal");
	if (st!=LPSolver::Status::Optimal) return 1;
	LPSolver& lp = *ls.mylinearsolver;
	print_lp(lp, names);
	Vector x=lp.not_proved_primal_sol(), pi=lp.not_proved_dual_sol(), rc(n);
	lp.not_proved_reduced_costs(rc);
	std::vector<int> rs(lp.nb_rows()), cs(n);
	lp.basis_status(&rs[0], &cs[0]);
	printf("LP minimum = %.9g\n", lp.minimum().mid());
	print_vec("primal x*", x);
	print_vec("row duals pi (bound rows x1,x2,y, then constraint rows)", pi);
	print_vec("reduced costs r (columns x1,x2,y)", rc);
	printf("basis status (0 ON_UPPER,1 ON_LOWER,4 BASIC): rows");
	for (size_t r=0; r<rs.size(); r++) printf(" %d", rs[r]);
	printf(" | columns"); for (int j=0; j<n; j++) printf(" %d", cs[j]);
	printf("\n");

	Vector cdual(m);
	for (int i=0; i<m; i++) cdual[i]=dual[n+i];
	printf("\nscores (w = diam):\n  var   w     pi_row      r        mu=pi_row+r   V0(t=0)   V1(SoPlex)  V2(t=mu)  V3\n");
	for (int j=0; j<n; j++) {
		double w=box[j].diam();
		double mu=pi[j]+rc[j];
		Interval nl(0.0);
		for (int i=0; i<m; i++) nl += cdual[i]*(J[i][j]-J2[i][j].mid());
		printf("  %-4s %5g  %10.6g %10.6g %10.6g   %9.6g %9.6g %9.6g %9.6g\n", names[j], w, pi[j], rc[j], mu,
				lsmear_score(0.0, J, cdual, n, m, j, w), lsmear_score(pi[j], J, cdual, n, m, j, w),
				lsmear_score(mu, J, cdual, n, m, j, w), (nl*w).mag());
	}
	int lvar = ls.var_to_bisect(J, box);
	printf("LSmear::var_to_bisect chooses: %s\n", lvar>=0? names[lvar] : "-1");

	/*---- the same LP with 3 equivalent representations of the bounds (SoPlex directly) ----*/
	printf("\n== same LP, three equivalent representations of the bounds of x1, x2, y\n");
	const char* rep_name[3] = { "rows+columns (as LSmear)", "bound rows only (columns free)", "column bounds only (bound rows free)" };
	for (int rep=0; rep<3; rep++) {
		soplex::SoPlex sp;
		sp.setIntParam(soplex::SoPlex::VERBOSITY, soplex::SoPlex::VERBOSITY_ERROR);
		sp.setIntParam(soplex::SoPlex::OBJSENSE, soplex::SoPlex::OBJSENSE_MINIMIZE);
		sp.setRealParam(soplex::SoPlex::FEASTOL, LPSolver::default_tolerance);
		sp.setRealParam(soplex::SoPlex::OPTTOL, LPSolver::default_tolerance);
		soplex::DSVectorReal empty(0);
		for (int j=0; j<n; j++) {
			Interval b=lp.bounds(j);
			if (rep==1) sp.addColReal(soplex::LPColReal(lp.cost(j), empty, soplex::infinity, -soplex::infinity));
			else        sp.addColReal(soplex::LPColReal(lp.cost(j), empty, b.ub(), b.lb()));
		}
		for (int r=0; r<lp.nb_rows(); r++) {
			Vector row=lp.row(r);
			soplex::DSVectorReal v(n);
			for (int j=0; j<n; j++) if (row[j]!=0) v.add(j, row[j]);
			if (r<n && rep==2) sp.addRowReal(soplex::LPRowReal(-soplex::infinity, v, soplex::infinity));
			else sp.addRowReal(soplex::LPRowReal(lp.lhs(r), v, lp.rhs(r)));
		}
		sp.solve();
		soplex::DVectorReal d(lp.nb_rows()), rcv(n), p(n);
		sp.getPrimalReal(p); sp.getDualReal(d); sp.getRedCostReal(rcv);
		printf("-- %s: status %d, minimum %.9g, x* = (%g, %g, %g)\n", rep_name[rep], (int) sp.status(), sp.objValueReal(), p[0], p[1], p[2]);
		Vector cd(m);
		for (int i=0; i<m; i++) cd[i]=d[n+i];
		printf("   constraint duals (goal, c1) = (%.6g, %.6g)\n", cd[0], cd[1]);
		for (int j=0; j<n; j++) {
			double w=box[j].diam();
			printf("   %-3s pi_row=%9.6g  r=%9.6g  mu=%9.6g  -> LSmear score w|pi_row+sum pi J| = %.6g\n",
					names[j], d[j], rcv[j], d[j]+rcv[j], lsmear_score(d[j], J, cd, n, m, j, w));
		}
	}
	return 0;
}

/*------------------------------------------------------------------------*/
static int toy_audit(int argc, char** argv) {
	printf("file\tobjective\tgoal_row_on_box\tgtc_box\tgoal_row_mid\tgtc_mid\n");
	for (int a=0; a<argc; a++) {
		System sys(argv[a]);
		ExtendedSystem ext(sys, NormalizedSystem::default_eps_h);
		ToyLSmear ls(ext, OptimizerConfig::default_eps_x);
		int n=ext.nb_var, m=ext.f_ctrs.image_dim(), g=ls.gctr();
		IntervalVector box(ext.box);
		IntervalMatrix J(m, n), J2(m, n);
		ext.f_ctrs.jacobian(box, J);
		IntervalVector box2(IntervalVector(box.mid()).inflate(1e-8));
		box2 &= box;
		ext.f_ctrs.jacobian(box2, J2);
		std::string obj;
		{ std::stringstream ss; ss << sys.goal->expr(); obj=ss.str(); }
		printf("%s\t%s\t", argv[a], obj.c_str());
		for (int j=0; j<n; j++) printf("%s[%.12g,%.12g]", j?" ":"", J[g][j].lb(), J[g][j].ub());
		printf("\t%d\t", ls.gtc(J, g) ? 1 : 0);
		for (int j=0; j<n; j++) printf("%s[%.12g,%.12g]", j?" ":"", J2[g][j].lb(), J2[g][j].ub());
		printf("\t%d\n", ls.gtc(J2, g) ? 1 : 0);
	}
	return 0;
}

/*------------------------------------------------------------------------*/
#ifdef F2_C1
static int toy_c1(const char* file) {
	System sys(file);
	ExtendedSystem ext(sys, NormalizedSystem::default_eps_h);
	int n=ext.nb_var, m=ext.f_ctrs.image_dim(), y=ext.goal_var();
	const char* names[3] = { "x", "u", "y" };
	IntervalVector box(ext.box);
	IntervalMatrix J(m, n), J2(m, n);
	ext.f_ctrs.jacobian(box, J);
	IntervalVector box2(IntervalVector(box.mid()).inflate(1e-8));
	box2 &= box;
	ext.f_ctrs.jacobian(box2, J2);
	printf("== F2b toy: %s\nbox: x=[%g,%g] u=[%g,%g] y=[%g,%g]\n", file, box[0].lb(), box[0].ub(), box[1].lb(), box[1].ub(), box[y].lb(), box[y].ub());
	for (int i=0; i<m; i++) {
		printf("  constraint %d%s: J on box =", i, i==0? " (goal: u - y)" : "");
		for (int j=0; j<n; j++) printf(" [%g,%g]", J[i][j].lb(), J[i][j].ub());
		printf("   a = mid(J2) =");
		for (int j=0; j<n; j++) printf(" %.9g", J2[i][j].mid());
		printf("\n");
	}
	for (int c1=0; c1<=1; c1++) {
		ToyLSmear ls(ext, OptimizerConfig::default_eps_x);
		ls.set_keep_goal_row(c1);
		printf("\n-- %s: goal_to_consider(J2,0) = %d\n", c1? "C1 (goal row kept)" : "original LSmear", ls.gtc(J2,0)?1:0);
		Vector dual(n+m);
		LPSolver::Status st = ls.getdual(J2, box, dual);
		print_lp(*ls.mylinearsolver, names);
		Vector pi = ls.mylinearsolver->not_proved_dual_sol();
		int k=0;
		for (int i=0; i<m; i++) if (std::fabs(dual[n+i])>1e-10) k++;
		printf("  LP minimum = %.9g, primal = (%g, %g, %g)\n", ls.mylinearsolver->minimum().mid(),
				ls.mylinearsolver->not_proved_primal_sol()[0], ls.mylinearsolver->not_proved_primal_sol()[1], ls.mylinearsolver->not_proved_primal_sol()[2]);
		print_vec("  row duals", pi);
		printf("  constraint duals (goal, c1, c2) = (%g, %g, %g): k = %d non-zero -> getdual returns %s\n",
				dual[n], dual[n+1], dual[n+2], k, st==LPSolver::Status::Optimal? "Optimal (LP used)" : "Unknown (fallback to SmearSumRelative)");
		if (st==LPSolver::Status::Optimal)
			for (int j=0; j<n; j++) {
				Interval s=dual[j];
				for (int i=0; i<m; i++) s += dual[n+i]*J[i][j];
				s*=box[j].diam();
				printf("  LSmear score %s = |%.6g + sum_i pi_i J_i%s| * %g = %g\n", names[j], dual[j], names[j], box[j].diam(), s.mag());
			}
		int lvar=ls.var_to_bisect(J, box);
		printf("  var_to_bisect -> %s (LP decisions %ld, fallbacks %ld)\n", names[lvar], ls.nb_lp_decisions, ls.nb_var_to_bisect-ls.nb_lp_decisions);
	}
	return 0;
}
#endif

int main(int argc, char** argv) {
	if (argc<3) { fprintf(stderr, "usage: f2_toy split|audit|c1 ...\n"); return 1; }
	if (strcmp(argv[1],"split")==0 && argc==5) return toy_split(argv[2], atof(argv[3]), atof(argv[4]));
	if (strcmp(argv[1],"audit")==0) return toy_audit(argc-2, argv+2);
#ifdef F2_C1
	if (strcmp(argv[1],"c1")==0) return toy_c1(argv[2]);
#endif
	fprintf(stderr, "bad arguments\n");
	return 1;
}
