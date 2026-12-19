// diagnostic: which constraints of a .bch, contracted alone with HC4 (on the normalized system, eps_h as in
// DefaultOptimizerConfig), make the initial box empty; and fixpoint HC4 with all of them.
#include "ibex.h"
#include <cstdio>
using namespace ibex;
int main(int argc, char** argv) {
	System sys(argv[1], ExprNode::default_simpl_level);
	double eps = argc > 2 ? atof(argv[2]) : NormalizedSystem::default_eps_h;
	NormalizedSystem nsys(sys, eps);
	printf("nb_var %d nb_ctr(norm) %d eps_h %g\n", nsys.nb_var, nsys.nb_ctr, eps);
	for (int k = 0; k < nsys.nb_ctr; k++) {
		IntervalVector b(nsys.box);
		CtcFwdBwd c(nsys.ctrs[k]);
		c.contract(b);
		Interval v = nsys.ctrs[k].f.eval(nsys.box);
		if (b.is_empty()) printf("ctr %d alone -> EMPTY; f(box)=[%.17g,%.17g]\n", k, v.lb(), v.ub());
	}
	IntervalVector b(nsys.box);
	CtcHC4 hc4(nsys.ctrs, 0.01, true);
	hc4.contract(b);
	printf("HC4 fixpoint, all ctrs: %s\n", b.is_empty() ? "EMPTY" : "not empty");
	// incremental: smallest prefix of constraints whose HC4 fixpoint is empty
	for (int m = 1; m <= nsys.nb_ctr; m++) {
		Array<NumConstraint> a(m); for (int k = 0; k < m; k++) a.set_ref(k, nsys.ctrs[k]);
		IntervalVector bb(nsys.box); CtcHC4 h(a, 0.01, true); h.contract(bb);
		if (bb.is_empty()) { printf("first empty prefix: ctrs 0..%d\n", m-1); break; }
	}
	return 0;
}
