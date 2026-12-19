// F5-2a: structural signature of a .bch, invariant under any permutation of the variables, used to find
// duplicates between the converted COCONUT instances and the existing benchmarks (benchs/optim/*/*.bch).
//
// usage: bchsig <file.bch>      -> one tab-separated line:
//   file nb_var nb_ctr n_eq n_ineq domains_sha goal_a goal_b ctrs_a_sha
// The probe points give every variable a value that depends only on its own domain [l,u]:
//   a: l+0.3719*(u-l) if bounded, l+0.3719 / u-0.3719 if half-bounded, 0.3719 if free; b: the same with 0.6123.
// Two problems that are equal up to a permutation of the variables therefore have the same domains multiset,
// the same objective value at a and at b, and the same multiset of constraint values at a (up to rounding).

#include "ibex.h"
#include <cstdio>
#include <string>
#include <vector>
#include <algorithm>
#include <sstream>
#include <functional>

using namespace std;
using namespace ibex;

static double probe(const Interval& d, double t) {
	bool fl = d.lb() > NEG_INFINITY, fu = d.ub() < POS_INFINITY;
	if (fl && fu) return d.lb() + t*(d.ub()-d.lb());
	if (fl) return d.lb() + t;
	if (fu) return d.ub() - t;
	return t;
}

static string hexd(double v) { char b[32]; snprintf(b, sizeof b, "%a", v); return b; }
static string rnd(double v) { if (!std::isfinite(v)) return "nan"; char b[32]; snprintf(b, sizeof b, "%.9e", v); return b; }

int main(int argc, char** argv) {
	if (argc != 2) { fprintf(stderr, "usage: %s <file.bch>\n", argv[0]); return 1; }
	try {
		System sys(argv[1], ExprNode::default_simpl_level);
		int n = sys.nb_var;
		vector<string> doms;
		for (int j=0; j<n; j++) doms.push_back(hexd(sys.box[j].lb()) + ":" + hexd(sys.box[j].ub()));
		sort(doms.begin(), doms.end());
		string dj; for (auto& s : doms) dj += s + ";";
		IntervalVector a(n), b(n);
		for (int j=0; j<n; j++) { a[j] = Interval(probe(sys.box[j], 0.3719)); b[j] = Interval(probe(sys.box[j], 0.6123)); }
		double ga = sys.goal ? sys.goal->eval(a).mid() : 0, gb = sys.goal ? sys.goal->eval(b).mid() : 0;
		int neq = 0; for (int k=0; k<sys.nb_ctr; k++) if (sys.ops[k] == EQ) neq++;
		string cj = "";
		if (sys.nb_ctr > 0) {
			IntervalVector ca = sys.f_ctrs.eval_vector(a);
			vector<string> cv; for (int k=0; k<sys.nb_ctr; k++) cv.push_back(rnd(fabs(ca[k].mid())));
			sort(cv.begin(), cv.end()); for (auto& s : cv) cj += s + ";";
		}
		printf("%s\t%d\t%d\t%d\t%d\t%016zx\t%s\t%s\t%016zx\n", argv[1], n, sys.nb_ctr, neq, sys.nb_ctr-neq,
		       std::hash<string>()(dj), rnd(ga).c_str(), rnd(gb).c_str(), std::hash<string>()(cj));
	} catch (SyntaxError& e) {
		printf("%s\tSYNTAX_ERROR\n", argv[1]); return 2;
	}
	return 0;
}
