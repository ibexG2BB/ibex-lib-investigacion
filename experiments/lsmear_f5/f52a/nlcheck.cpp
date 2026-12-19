// F5-2a: checks that a converted .bch is the same problem as its .nl, with two independent readers:
//   - ASL's own evaluator (fg_read + objval/conival), which does not use the IBEX reader at all;
//   - IBEX's Minibex parser on the .bch, exactly as f4_run loads it (System(file, default_simpl_level)).
//
// usage: nlcheck <file.nl> <file.bch> <npoints> <seed> <out.json> [points.csv]
// (optional points.csv: every sampled point and IBEX interval values, for the operator tests f52a_optests.py)
//
// Structural checks (exact): number of variables; every variable domain, bit for bit; the sequence of
// constraints expected from the .nl bounds (=, >=, <=; a range lb<=g<=ub gives >= then <=), compared with
// the operators of the .bch; presence and sense of the objective.
// Numerical checks: at npoints points (deterministic, from seed), each function of the .bch is evaluated
// with IBEX (interval enclosure at the point) and compared with ASL's value:
//   objective:    IBEX goal(x)  vs  s*objval(x), with s=+1 (minimize) or -1 (maximize)
//   constraint k: IBEX f_k(x)   vs  conival_i(x) - rhs_k
// disc = distance from ASL's value to IBEX's interval / max(1,|ASL value|).
// Points where ASL reports an evaluation error are counted separately; a point where ASL gives a finite
// value but IBEX gives an empty or unbounded interval is a DOMAIN MISMATCH.

#include "ibex.h"
#include "amplsolvers/asl.h"
// ASL redefines printf/fprintf/snprintf with its own versions, whose number formatting relies on dtoa_r;
// with -DNo_dtoa (needed to link with GAOL) they print garbage. Use the C library ones.
#undef printf
#undef fprintf
#undef snprintf
#undef vsnprintf
#undef sprintf

#include <cstdio>
#include <cstring>
#include <cmath>
#include <fstream>
#include <random>
#include <sstream>
#include <string>
#include <vector>
#include <algorithm>

using namespace std;
using namespace ibex;

struct Stat { long valid=0, asl_err=0, both_undef=0, asl_err_ibex_ok=0, domain_mismatch=0; double max_disc=0; };

static string jstr(const string& s) { string r="\""; for (char c : s) { if (c=='"'||c=='\\') r+='\\'; r+=c; } return r+"\""; }
static string fmtd(double v) { if (std::isinf(v)) return v>0? "\"inf\"" : "\"-inf\""; if (std::isnan(v)) return "\"nan\""; char b[40]; snprintf(b, sizeof b, "%.6g", v); return b; }

int main(int argc, char** argv) {
	if (argc != 6 && argc != 7) { fprintf(stderr, "usage: %s <file.nl> <file.bch> <npoints> <seed> <out.json> [points.csv]\n", argv[0]); return 1; }
	FILE* pcsv = (argc == 7) ? fopen(argv[6], "w") : NULL;
	string nlfile = argv[1], bch = argv[2], js = argv[5];
	int npoints = atoi(argv[3]); unsigned long seed = strtoul(argv[4], NULL, 10);

	// ---------- ASL ----------
	ASL* asl = ASL_alloc(ASL_read_fg);
	char* stub = strdup(nlfile.c_str());
	FILE* nl = jac0dim(stub, (fint) strlen(stub));
	want_xpi0 = 1;
	int rd = fg_read(nl, ASL_return_read_err);   // F5-2a amendment A1
	if (rd != 0) { ofstream(js) << "{\"nl\":" << jstr(nlfile) << ",\"verdict\":\"ASL_ILEGIBLE\",\"fg_read\":" << rd << "}\n"; return 5; }
	int n = n_var, m = n_con;
	vector<double> lbv(n), ubv(n), x0(n, 0.0);
	for (int j=0; j<n; j++) { lbv[j] = Uvx ? LUv[j] : LUv[2*j]; ubv[j] = Uvx ? Uvx[j] : LUv[2*j+1]; }
	bool has_x0 = (X0 != NULL);
	if (has_x0) for (int j=0; j<n; j++) x0[j] = X0[j];
	double sense = (n_obj>0 && objtype[0]==1) ? -1.0 : 1.0;
	// expected constraints of the .bch, in order: (asl row, op, rhs)
	struct Exp { int row; CmpOp op; double rhs; };
	vector<Exp> expc;
	for (int i=0; i<m; i++) {
		double lb = Urhsx ? LUrhs[i] : LUrhs[2*i], ub = Urhsx ? Urhsx[i] : LUrhs[2*i+1];
		bool fl = lb > negInfinity, fu = ub < Infinity;
		if (fl && fu && lb==ub) expc.push_back({i, EQ, lb});
		else if (fl && fu) { expc.push_back({i, GEQ, lb}); expc.push_back({i, LEQ, ub}); }
		else if (fl) expc.push_back({i, GEQ, lb});
		else if (fu) expc.push_back({i, LEQ, ub});
	}

	// ---------- IBEX, as f4_run loads it ----------
	System sys(bch.c_str(), ExprNode::default_simpl_level);

	ostringstream o;
	o << "{\"nl\":" << jstr(nlfile) << ",\"bch\":" << jstr(bch) << ",\"n_var\":" << n << ",\"n_con\":" << m
	  << ",\"has_x0\":" << has_x0 << ",\"npoints\":" << npoints << ",\"seed\":" << seed;

	// ---------- structural checks ----------
	bool s_nvar = (sys.nb_var == n);
	long box_mismatch = 0;
	if (s_nvar) for (int j=0; j<n; j++) {
		double l = sys.box[j].lb(), u = sys.box[j].ub();
		bool okl = (lbv[j] <= negInfinity) ? (l == NEG_INFINITY) : (l == lbv[j]);
		bool oku = (ubv[j] >= Infinity) ? (u == POS_INFINITY) : (u == ubv[j]);
		if (!okl || !oku) box_mismatch++;
	}
	bool s_nctr = (sys.nb_ctr == (int) expc.size());
	long op_mismatch = 0;
	if (s_nctr) for (int k=0; k<sys.nb_ctr; k++) if (sys.ops[k] != expc[k].op) op_mismatch++;
	bool s_goal = (sys.goal != NULL);
	bool structural_ok = s_nvar && box_mismatch==0 && s_nctr && op_mismatch==0 && s_goal;
	o << ",\"s_nvar\":" << s_nvar << ",\"box_mismatch\":" << box_mismatch << ",\"s_nctr\":" << s_nctr
	  << ",\"ibex_nb_ctr\":" << sys.nb_ctr << ",\"expected_nb_ctr\":" << expc.size() << ",\"op_mismatch\":" << op_mismatch
	  << ",\"s_goal\":" << s_goal << ",\"structural_ok\":" << structural_ok;
	if (!structural_ok) { o << ",\"verdict\":\"FALLA_ESTRUCTURA\"}\n"; ofstream(js) << o.str(); return 4; }

	// ---------- sampling box (finite) ----------
	vector<double> lo(n), hi(n);
	for (int j=0; j<n; j++) {
		bool fl = lbv[j] > negInfinity, fu = ubv[j] < Infinity;
		if (fl && fu) { lo[j]=lbv[j]; hi[j]=ubv[j]; }
		else if (fl) { double w = 10*max(1.0, fabs(lbv[j])); lo[j]=lbv[j]; hi[j]=lbv[j]+w; }
		else if (fu) { double w = 10*max(1.0, fabs(ubv[j])); lo[j]=ubv[j]-w; hi[j]=ubv[j]; }
		else { double c = x0[j], w = 10*max(1.0, fabs(c)); lo[j]=c-w; hi[j]=c+w; }
	}
	mt19937_64 rng(seed);
	uniform_real_distribution<double> U(0.0, 1.0);
	normal_distribution<double> N01(0.0, 1.0);
	auto clip = [&](int j, double v) { return min(max(v, lbv[j]), ubv[j]); };

	vector<Stat> st(1 + sys.nb_ctr); // 0 = objective
	vector<double> x(n);
	IntervalVector X(n);
	for (int p=0; p<npoints; p++) {
		for (int j=0; j<n; j++) {
			if (p == 0) x[j] = clip(j, x0[j]);                                   // initial point of the .nl
			else if (p == 1) x[j] = 0.5*(lo[j]+hi[j]);                           // middle of the sampling box
			else if (has_x0 && p % 5 < 2) x[j] = clip(j, x0[j] + 0.1*max(1.0, fabs(x0[j]))*N01(rng)); // near x0
			else x[j] = lo[j] + (hi[j]-lo[j])*U(rng);                            // uniform in the sampling box
			X[j] = Interval(x[j]);
		}
		// objective
		{
			fint ne = 0; double fa = objval(0, x.data(), &ne);
			Interval fi = sys.goal->eval(X);
			if (pcsv) { fprintf(pcsv, "%d", p); for (int j=0; j<n; j++) fprintf(pcsv, ",%.17g", x[j]); fprintf(pcsv, ",%.17g,%.17g", fi.lb(), fi.ub()); }
			bool aok = (ne == 0) && std::isfinite(fa);
			bool iok = !fi.is_empty() && !fi.is_unbounded();
			Stat& s = st[0];
			if (!aok && !iok) s.both_undef++;
			else if (!aok) s.asl_err_ibex_ok++;
			else if (!iok) s.domain_mismatch++;
			else { double v = sense*fa; double d = (v < fi.lb() ? fi.lb()-v : (v > fi.ub() ? v-fi.ub() : 0)) / max(1.0, fabs(v)); s.valid++; s.max_disc = max(s.max_disc, d); }
			if (!aok) s.asl_err++;
		}
		// constraints
		if (sys.nb_ctr > 0) {
			// amendment A2: each constraint is evaluated on its own. With eval_vector, one undefined component
			// makes the whole IBEX vector empty, and every other constraint would be counted as a domain mismatch.
			IntervalVector ci(sys.nb_ctr);
			for (int k=0; k<sys.nb_ctr; k++) ci[k] = sys.f_ctrs[k].eval(X);
			if (pcsv) for (int k=0; k<sys.nb_ctr; k++) fprintf(pcsv, ",%.17g,%.17g", ci[k].lb(), ci[k].ub());
			vector<double> ca(m); vector<char> caok(m);
			for (int i=0; i<m; i++) { fint ne = 0; ca[i] = conival(i, x.data(), &ne); caok[i] = (ne == 0) && std::isfinite(ca[i]); }
			for (int k=0; k<sys.nb_ctr; k++) {
				Stat& s = st[1+k];
				bool aok = caok[expc[k].row];
				bool iok = !ci[k].is_empty() && !ci[k].is_unbounded();
				if (!aok && !iok) s.both_undef++;
				else if (!aok) s.asl_err_ibex_ok++;
				else if (!iok) s.domain_mismatch++;
				else { double v = ca[expc[k].row] - expc[k].rhs; double d = (v < ci[k].lb() ? ci[k].lb()-v : (v > ci[k].ub() ? v-ci[k].ub() : 0)) / max(1.0, fabs(v)); s.valid++; s.max_disc = max(s.max_disc, d); }
				if (!aok) s.asl_err++;
			}
		}
		if (pcsv) fprintf(pcsv, "\n");
	}
	if (pcsv) fclose(pcsv);

	// ---------- summary ----------
	double max_disc = 0; long min_valid = npoints, dm = 0, aeio = 0; int worst = -1;
	for (size_t k=0; k<st.size(); k++) {
		if (st[k].max_disc > max_disc) { max_disc = st[k].max_disc; worst = (int) k; }
		min_valid = min(min_valid, st[k].valid); dm += st[k].domain_mismatch; aeio += st[k].asl_err_ibex_ok;
	}
	o << ",\"n_functions\":" << st.size() << ",\"max_disc\":" << fmtd(max_disc) << ",\"worst_function\":" << worst
	  << ",\"min_valid\":" << min_valid << ",\"domain_mismatch\":" << dm << ",\"asl_err_ibex_ok\":" << aeio
	  << ",\"obj_valid\":" << st[0].valid << ",\"obj_max_disc\":" << fmtd(st[0].max_disc);
	o << ",\"per_function\":[";
	for (size_t k=0; k<st.size(); k++) {
		if (k) o << ",";
		o << "[" << st[k].valid << "," << st[k].asl_err << "," << st[k].both_undef << "," << st[k].asl_err_ibex_ok << "," << st[k].domain_mismatch << "," << fmtd(st[k].max_disc) << "]";
	}
	o << "]}\n";
	ofstream(js) << o.str();
	ASL_free(&asl);
	return 0;
}
