//============================================================================
//                                  I B E X
// File        : ibex_LSmearDualLog.cpp
// License     : See the LICENSE file
// Created     : Dec 2026 (experimental branch exp/lsmear-f2, diagnostic F2a)
//============================================================================

#include "ibex_LSmearDualLog.h"
#include "ibex_Exception.h"

#include <cmath>
#include <algorithm>

namespace ibex {

namespace {

const double ZERO_MULT = 1e-10; // as LSmear: |multiplier| > 1e-10 is "non-zero" (ibex_LSmear.cpp:103)
const double SCORE_MIN = 1e-10; // as LSmear: a candidate needs a score > 1e-10 (ibex_LSmear.cpp:160)
const double SIGN_TOL  = 1e-9;  // sign / complementarity tolerance (= LP tolerance of LSmear)
const double ACT_TOL   = 1e-9;  // relative tolerance for "active row" / "at bound" (= LP feasibility tolerance)
const double LIN_TOL   = 1e-12; // relative tolerance for "J_ij is the point a_ij"
const double SOPLEX_INF= 1e99;  // |side| >= this is an infinite side (soplex::infinity = 1e100)

// SoPlex SPxSolver::VarStatus
const int ST_ON_UPPER=0, ST_ON_LOWER=1, ST_FIXED=2, ST_BASIC=4;

struct Sel { int win; int k; double s1; double s2; };

// LSmear selection rule (ibex_LSmear.cpp:143-170) applied to a vector of scores
Sel select(const std::vector<double>& s, int goal_var, bool y_ok) {
	Sel r; r.win=-1; r.k=0; r.s1=0.0; r.s2=0.0;
	double max=0.0;
	for (int j=0; j<(int) s.size(); j++) {
		if (s[j] > SCORE_MIN && (j!=goal_var || y_ok)) {
			r.k++;
			if (s[j] > max) { r.s2=max; max=s[j]; r.win=j; }
			else if (s[j] > r.s2) r.s2=s[j];
		}
	}
	r.s1=max;
	if (r.k==1 && r.win==goal_var) r.win=-1;
	return r;
}

// w * max(|t+lo|,|t+hi|): the LSmear score of a variable as a function of the
// part t of its bound multiplier that is put on the bound row
double split_score(double t, double lo, double hi, double w) {
	return w*std::max(std::fabs(t+lo), std::fabs(t+hi));
}

bool near(double a, double b, double scale) {
	return std::fabs(a-b) <= ACT_TOL*std::max(1.0, scale);
}

void json_num(FILE* f, double x) {
	if (std::isnan(x)) fprintf(f, "NaN");
	else if (std::isinf(x)) fprintf(f, x>0? "Infinity" : "-Infinity");
	else fprintf(f, "%.17g", x);
}

void json_vec(FILE* f, const Vector& v) {
	fprintf(f, "[");
	for (int i=0; i<v.size(); i++) { if (i) fprintf(f, ","); json_num(f, v[i]); }
	fprintf(f, "]");
}

} // end anonymous namespace

LSmearDualLog::LSmearDualLog(const std::string& prefix, long var_every, long var_first,
		long raw_every, long raw_first) :
		var_every(var_every), var_first(var_first), raw_every(raw_every), raw_first(raw_first), dec(0) {

	fdec = fopen((prefix+".dec.csv").c_str(), "w");
	fvar = fopen((prefix+".var.csv").c_str(), "w");
	fraw = fopen((prefix+".raw.jsonl").c_str(), "w");
	if (!fdec || !fvar || !fraw) ibex_error("[LSmearDualLog] cannot open the log files");
	buf_dec = new char[1<<22];
	buf_var = new char[1<<22];
	setvbuf(fdec, buf_dec, _IOFBF, 1<<22);
	setvbuf(fvar, buf_var, _IOFBF, 1<<22);

	fprintf(fdec, "dec,bis,n,m,R,k,lvar,lp_min,y_lb,y_ok,n_elig,rc_ok,bs_ok");
	const char* vn[4] = { "v1", "v0", "v2", "v3" };
	for (int v=0; v<4; v++) fprintf(fdec, ",%s_win,%s_k,%s_s1,%s_s2", vn[v], vn[v], vn[v], vn[v]);
	fprintf(fdec, ",id_abs,id_max,id_rel,v23_rel,res_std,res_opp"
			",sgn_row,sgn_col,cs_row,cs_col"
			",n_mu,n_mu_row,n_mu_col,n_mu_split,n_mu_opp"
			",n_act_rows,n_at_bnd,deg,n_col_nb,n_brow_nb,n_both_nb"
			",robust,n_lin,win_lin,v1y_rel,y_atb\n");

	fprintf(fvar, "dec,j,elig,lb,ub,w,x,cstat,rstat,pirow,rc,mu,atb,B_lo,B_hi,N_lo,N_hi,lin,V0,V1,V2,V3,Sid,smin,smax\n");

	// (F4) V2-N, passive and independent of LSmear (experiments/lsmear_f4/PREREG_F4.md, 2.6)
	fv2n    = fopen((prefix+".v2n.csv").c_str(), "w");
	fv2nvar = fopen((prefix+".v2nvar.csv").c_str(), "w");
	if (!fv2n || !fv2nvar) ibex_error("[LSmearDualLog] cannot open the V2-N log files");
	buf_v2n = new char[1<<20];
	buf_v2nvar = new char[1<<20];
	setvbuf(fv2n, buf_v2n, _IOFBF, 1<<20);
	setvbuf(fv2nvar, buf_v2nvar, _IOFBF, 1<<20);
	fprintf(fv2n, "dec,bis,m,R,v2n_on,lvar,lvar_fin,rc_ok,v2_win,v2_k,act_case,n2_win,n2_k,n2_s1,n2_s2,pred"
			",n_above,n_x_above,n_x_linr,n_x_linr_above,max_linr_ratio,max_x_ratio,y_ratio,n2_win_linr"
			",rho_max,rho_linr_max\n");
	fprintf(fv2nvar, "dec,j,elig,w,V2,S,eps,ratio,linr,rho_u\n");
}

LSmearDualLog::~LSmearDualLog() {
	fclose(fdec);
	fclose(fvar);
	fclose(fraw);
	fclose(fv2n);
	fclose(fv2nvar);
	delete[] buf_dec;
	delete[] buf_var;
	delete[] buf_v2n;
	delete[] buf_v2nvar;
}

void LSmearDualLog::record(const LPSolver& lp, int goal_var, const std::vector<int>& nb_lctrs,
		const IntervalMatrix& J, const IntervalVector& box, const Vector& dual,
		const std::vector<char>& elig, bool y_ok, int lvar, long bis_row,
		int lvar_fin, bool v2n_on) {

	const int n = lp.nb_vars();
	const int m = (int) nb_lctrs.size();
	const int R = lp.nb_rows();

	/*------------- read the LP (read-only accessors) -------------*/
	Vector pi = lp.not_proved_dual_sol();      // one dual per LP row
	Vector x  = lp.not_proved_primal_sol();
	Vector c  = lp.cost();
	Vector rc(n);
	bool rc_ok = lp.not_proved_reduced_costs(rc);
	if (!rc_ok) for (int j=0; j<n; j++) rc[j]=NAN;
	std::vector<int> rstat(R, -1), cstat(n, -1);
	bool bs_ok = lp.basis_status(&rstat[0], &cstat[0]);
	std::vector<Vector> rows;
	rows.reserve(R);
	Vector lhs(R), rhs(R);
	for (int r=0; r<R; r++) {
		rows.push_back(lp.row(r));
		lhs[r]=lp.lhs(r);
		rhs[r]=lp.rhs(r);
	}
	double lp_min = lp.minimum().mid();

	// first LP row of each constraint and aggregated coefficients a_ij
	std::vector<int> first_row(m, -1);
	{
		int rr=n;
		for (int i=0; i<m; i++) { if (nb_lctrs[i]>0) first_row[i]=rr; rr+=nb_lctrs[i]; }
	}
	Matrix a(m, n);
	for (int i=0; i<m; i++)
		for (int j=0; j<n; j++)
			a[i][j] = first_row[i]>=0 ? rows[first_row[i]][j] : 0.0;

	int k=0;
	for (int i=0; i<m; i++) if (std::fabs(dual[n+i])>ZERO_MULT) k++;

	/*------------- stationarity residuals c = A^T pi + r (SoPlex) -------------*/
	double res_std=0, res_opp=0, scale=1.0;
	for (int j=0; j<n; j++) {
		double atpi=0, sabs=std::fabs(c[j])+std::fabs(rc[j]);
		for (int r=0; r<R; r++) { atpi += pi[r]*rows[r][j]; sabs += std::fabs(pi[r]*rows[r][j]); }
		res_std = std::max(res_std, std::fabs(c[j]-atpi-rc[j]));
		res_opp = std::max(res_opp, std::fabs(c[j]-atpi+rc[j]));
		scale = std::max(scale, sabs);
	}
	res_std/=scale; res_opp/=scale;

	/*------------- signs (SoPlex rule, minimization) and complementarity -------------*/
	int sgn_row=0, sgn_col=0, cs_row=0, cs_col=0, n_act_rows=0;
	for (int r=0; r<R; r++) {
		if (bs_ok) {
			if (pi[r] < -SIGN_TOL && rstat[r]!=ST_ON_UPPER && rstat[r]!=ST_FIXED) sgn_row++;
			if (pi[r] >  SIGN_TOL && rstat[r]!=ST_ON_LOWER && rstat[r]!=ST_FIXED) sgn_row++;
		}
		double act=0, aabs=0;
		for (int j=0; j<n; j++) { act += rows[r][j]*x[j]; aabs += std::fabs(rows[r][j]*x[j]); }
		bool at_up = std::fabs(rhs[r]) < SOPLEX_INF && near(act, rhs[r], std::max(std::fabs(rhs[r]), aabs));
		bool at_lo = std::fabs(lhs[r]) < SOPLEX_INF && near(act, lhs[r], std::max(std::fabs(lhs[r]), aabs));
		if (std::fabs(pi[r]) > SIGN_TOL && !at_up && !at_lo) cs_row++;
		if (r>=n && (at_up || at_lo)) n_act_rows++;
	}
	std::vector<char> atb(n, 0);
	int n_at_bnd=0;
	for (int j=0; j<n; j++) {
		if (bs_ok) {
			if (rc[j] < -SIGN_TOL && cstat[j]!=ST_ON_UPPER && cstat[j]!=ST_FIXED) sgn_col++;
			if (rc[j] >  SIGN_TOL && cstat[j]!=ST_ON_LOWER && cstat[j]!=ST_FIXED) sgn_col++;
		}
		const Interval& bj = lp.bounds(j);
		if (near(x[j], bj.lb(), std::fabs(bj.lb())) || near(x[j], bj.ub(), std::fabs(bj.ub()))) atb[j]=1;
		if (atb[j]) n_at_bnd++;
		if (std::fabs(rc[j]) > SIGN_TOL && !atb[j]) cs_col++;
	}
	int deg = (n_act_rows + n_at_bnd > n) ? 1 : 0;
	int n_col_nb=0, n_brow_nb=0, n_both_nb=0;
	if (bs_ok)
		for (int j=0; j<n; j++) {
			bool cnb = cstat[j]!=ST_BASIC, rnb = rstat[j]!=ST_BASIC;
			if (cnb) n_col_nb++;
			if (rnb) n_brow_nb++;
			if (cnb && rnb) n_both_nb++;
		}

	/*------------- where is the bound multiplier mu_j = pi_row_j + r_j ? -------------*/
	int n_mu=0, n_mu_row=0, n_mu_col=0, n_mu_split=0, n_mu_opp=0;
	std::vector<double> mu(n);
	for (int j=0; j<n; j++) {
		mu[j] = pi[j] + rc[j];
		bool zr = std::fabs(pi[j]) <= ZERO_MULT, zc = std::fabs(rc[j]) <= ZERO_MULT;
		if (zr && zc) continue;
		n_mu++;
		if (!zr && zc) n_mu_row++;
		else if (zr && !zc) n_mu_col++;
		else if ((pi[j]>0) == (rc[j]>0)) n_mu_split++;
		else n_mu_opp++;
	}

	/*------------- scores -------------*/
	std::vector<double> V0(n,0.0), V1(n,0.0), V2(n,0.0), V3(n,0.0), Sid(n,0.0), smin(n,0.0), smax(n,0.0);
	std::vector<Interval> B(n, Interval(0.0)), N(n, Interval(0.0));
	std::vector<char> lin(n, 0);
	for (int j=0; j<n; j++) {
		double w = box[j].diam();
		// V1: exactly the code of LSmear::var_to_bisect (same operations, same order)
		Interval s1=Interval(0.0);
		Interval s0=Interval(0.0), s2=Interval(0.0), s3=Interval(0.0), sid=Interval(0.0);
		if (elig[j]) {
			s1=dual[j];
			for (int i=0; i<m; i++) s1 += dual[n+i] * J[i][j];

			for (int i=0; i<m; i++) s0 += dual[n+i] * J[i][j];
			B[j]=s0;

			s2 = Interval(dual[j]) + rc[j];
			for (int i=0; i<m; i++) s2 += dual[n+i] * J[i][j];

			for (int i=0; i<m; i++) s3 += dual[n+i] * (J[i][j] - a[i][j]);
			N[j]=s3;

			sid = Interval(c[j]) - rc[j];
			for (int i=0; i<m; i++) sid += dual[n+i] * (J[i][j] - a[i][j]);

			bool l=true;
			for (int i=0; i<m; i++) {
				if (std::fabs(dual[n+i])<=ZERO_MULT) continue;
				double sc=std::max(1.0, std::fabs(a[i][j]));
				if (J[i][j].diam() > LIN_TOL*sc || std::fabs(J[i][j].mid()-a[i][j]) > LIN_TOL*sc) { l=false; break; }
			}
			lin[j]=l;
		}
		s1*=w; s0*=w; s2*=w; s3*=w; sid*=w;
		V1[j]=s1.mag(); V0[j]=s0.mag(); V2[j]=s2.mag(); V3[j]=s3.mag(); Sid[j]=sid.mag();

		// range of the original score over all equivalent splits of the bound multiplier
		if (elig[j]) {
			double tlo=pi[j], thi=pi[j];
			if (atb[j] && std::fabs(mu[j])>ZERO_MULT) { tlo=std::min(0.0, mu[j]); thi=std::max(0.0, mu[j]); }
			double lo=B[j].lb(), hi=B[j].ub();
			smax[j] = std::max(split_score(tlo,lo,hi,w), split_score(thi,lo,hi,w));
			double ts = std::min(thi, std::max(tlo, -(lo+hi)/2));
			smin[j] = split_score(ts,lo,hi,w);
		}
	}

	Sel sel1=select(V1, goal_var, y_ok), sel0=select(V0, goal_var, y_ok);
	Sel sel2=select(V2, goal_var, y_ok), sel3=select(V3, goal_var, y_ok);

	int n_elig=0, n_lin=0;
	double id_abs=0, id_max=0, v23_abs=0, v2_max=0;
	for (int j=0; j<n; j++) {
		if (!elig[j]) continue;
		n_elig++;
		if (lin[j]) n_lin++;
		id_abs = std::max(id_abs, std::fabs(V1[j]-Sid[j]));
		id_max = std::max(id_max, V1[j]);
		if (j!=goal_var) {
			v23_abs = std::max(v23_abs, std::fabs(V2[j]-V3[j]));
			v2_max = std::max(v2_max, V2[j]);
		}
	}
	double id_rel = id_max>0 ? id_abs/id_max : NAN;
	double v23_rel = v2_max>0 ? v23_abs/v2_max : (v23_abs==0? 0.0 : NAN);

	// robustness of the V1 winner to the (arbitrary) split of the bound multipliers
	int robust=-1;
	int w1=sel1.win;
	if (w1>=0) {
		robust = smin[w1] > SCORE_MIN ? 1 : 0;
		bool other_sure=false;
		for (int j=0; j<n && robust; j++) {
			if (j==w1 || !elig[j] || (j==goal_var && !y_ok)) continue;
			if (smax[j] >= smin[w1]) robust=0;
			if (smin[j] > SCORE_MIN) other_sure=true;
		}
		if (robust && w1==goal_var && !other_sure) robust=0; // y could end up alone (-> fallback)
	}

	int win_lin = (w1>=0 && lin[w1]) ? 1 : 0;
	double v1y_rel = (elig[goal_var] && box[goal_var].diam()>0) ? V1[goal_var]/box[goal_var].diam()-1 : NAN;

	/*------------- write the decision row -------------*/
	fprintf(fdec, "%ld,%ld,%d,%d,%d,%d,%d,%.17g,%.17g,%d,%d,%d,%d",
			dec, bis_row, n, m, R, k, lvar, lp_min, box[goal_var].lb(), y_ok?1:0, n_elig, rc_ok?1:0, bs_ok?1:0);
	const Sel* sels[4] = { &sel1, &sel0, &sel2, &sel3 };
	for (int v=0; v<4; v++) fprintf(fdec, ",%d,%d,%.17g,%.17g", sels[v]->win, sels[v]->k, sels[v]->s1, sels[v]->s2);
	fprintf(fdec, ",%.17g,%.17g,%.17g,%.17g,%.17g,%.17g", id_abs, id_max, id_rel, v23_rel, res_std, res_opp);
	fprintf(fdec, ",%d,%d,%d,%d", sgn_row, sgn_col, cs_row, cs_col);
	fprintf(fdec, ",%d,%d,%d,%d,%d", n_mu, n_mu_row, n_mu_col, n_mu_split, n_mu_opp);
	fprintf(fdec, ",%d,%d,%d,%d,%d,%d", n_act_rows, n_at_bnd, deg, n_col_nb, n_brow_nb, n_both_nb);
	fprintf(fdec, ",%d,%d,%d,%.17g,%d\n", robust, n_lin, win_lin, v1y_rel, (int) atb[goal_var]);

	/*------------- per-variable rows (systematic sample) -------------*/
	if (dec < var_first || (var_every>0 && dec % var_every == 0) || forced_var.count(dec)) {
		for (int j=0; j<n; j++) {
			fprintf(fvar, "%ld,%d,%d,%.17g,%.17g,%.17g,%.17g,%d,%d,%.17g,%.17g,%.17g,%d",
					dec, j, (int) elig[j], box[j].lb(), box[j].ub(), box[j].diam(), x[j], cstat[j], rstat[j],
					pi[j], rc[j], mu[j], (int) atb[j]);
			fprintf(fvar, ",%.17g,%.17g,%.17g,%.17g,%d,%.17g,%.17g,%.17g,%.17g,%.17g,%.17g,%.17g\n",
					B[j].lb(), B[j].ub(), N[j].lb(), N[j].ub(), (int) lin[j],
					V0[j], V1[j], V2[j], V3[j], Sid[j], smin[j], smax[j]);
		}
	}

	/*------------- complete LP + Jacobian (smaller systematic sample) -------------*/
	if (dec < raw_first || (raw_every>0 && dec % raw_every == 0)) {
		fprintf(fraw, "{\"dec\":%ld,\"bis\":%ld,\"n\":%d,\"m\":%d,\"R\":%d,\"goal_var\":%d,\"lvar\":%d,\"y_ok\":%d,\"lp_min\":",
				dec, bis_row, n, m, R, goal_var, lvar, y_ok?1:0);
		json_num(fraw, lp_min);
		fprintf(fraw, ",\"nb_lctrs\":[");
		for (int i=0; i<m; i++) fprintf(fraw, "%s%d", i?",":"", nb_lctrs[i]);
		fprintf(fraw, "],\"elig\":[");
		for (int j=0; j<n; j++) fprintf(fraw, "%s%d", j?",":"", (int) elig[j]);
		fprintf(fraw, "],\"box_lb\":"); json_vec(fraw, box.lb());
		fprintf(fraw, ",\"box_ub\":"); json_vec(fraw, box.ub());
		fprintf(fraw, ",\"lpbox_lb\":"); json_vec(fraw, lp.bounds().lb());
		fprintf(fraw, ",\"lpbox_ub\":"); json_vec(fraw, lp.bounds().ub());
		fprintf(fraw, ",\"cost\":"); json_vec(fraw, c);
		fprintf(fraw, ",\"x\":"); json_vec(fraw, x);
		fprintf(fraw, ",\"pi\":"); json_vec(fraw, pi);
		fprintf(fraw, ",\"rc\":"); json_vec(fraw, rc);
		fprintf(fraw, ",\"dual\":"); json_vec(fraw, dual);
		fprintf(fraw, ",\"rstat\":[");
		for (int r=0; r<R; r++) fprintf(fraw, "%s%d", r?",":"", rstat[r]);
		fprintf(fraw, "],\"cstat\":[");
		for (int j=0; j<n; j++) fprintf(fraw, "%s%d", j?",":"", cstat[j]);
		fprintf(fraw, "],\"lhs\":"); json_vec(fraw, lhs);
		fprintf(fraw, ",\"rhs\":"); json_vec(fraw, rhs);
		fprintf(fraw, ",\"rows\":[");
		for (int r=0; r<R; r++) { if (r) fprintf(fraw, ","); json_vec(fraw, rows[r]); }
		fprintf(fraw, "],\"J_lb\":[");
		for (int i=0; i<m; i++) { if (i) fprintf(fraw, ","); json_vec(fraw, J[i].lb()); }
		fprintf(fraw, "],\"J_ub\":[");
		for (int i=0; i<m; i++) { if (i) fprintf(fraw, ","); json_vec(fraw, J[i].ub()); }
		fprintf(fraw, "]}\n");
	}

	/*------------- (F4) V2-N: passive computation, independent of LSmear (PREREG_F4.md, 2.3-2.6) -------------*/
	{
		const double U = std::ldexp(1.0, -53);           // unit roundoff of binary64
		const double K = (2.0*m + R + 10) * U;           // eps_j = (2m+R+10) u w_j S_j

		std::vector<int> row_ctr(R, -1);                 // constraint that generated each LP row (-1: bound row)
		{
			int rr=n;
			for (int i=0; i<m; i++) for (int t=0; t<nb_lctrs[i]; t++) row_ctr[rr++]=i;
			if (rr!=R) ibex_error("[LSmearDualLog] V2-N: unexpected number of LP rows");
		}

		std::vector<double> S(n, 0.0), eps(n, 0.0), rho_u(n, NAN);
		std::vector<char> linr(n, 0);
		for (int j=0; j<n; j++) {
			if (!elig[j]) continue;
			double s = std::fabs(c[j]);
			s += std::fabs(pi[j]);
			s += std::fabs(rc[j]);
			for (int r=n; r<R; r++) s += std::fabs(pi[r]) * J[row_ctr[r]][j].mag();
			S[j] = s;
			eps[j] = (K * box[j].diam()) * s;

			// stationarity residual rho_j = c_j - pi_row_j - r_j - sum_i d_i a_ij, in units of u*S_j
			double rh = c[j] - pi[j] - rc[j];
			for (int i=0; i<m; i++) rh -= dual[n+i]*a[i][j];
			rho_u[j] = s>0 ? std::fabs(rh)/(U*s) : NAN;

			// linearity at the decision (lin_r): every constraint row with pi_r != 0 has a
			// Jacobian entry of width <= 8u mag equal to its LP coefficient within 8u mag
			bool l=true;
			for (int r=n; r<R && l; r++) {
				if (pi[r]==0.0) continue;
				const Interval& Jrj = J[row_ctr[r]][j];
				const double mg = Jrj.mag();
				if (Jrj.diam() > 8*U*mg || std::fabs(Jrj.mid()-rows[r][j]) > 8*U*mg) l=false;
			}
			linr[j]=l;
		}

		// second pass, only where V2 (first pass) has no usable variable
		int act_case = -1; // -1: V2 undefined (reduced costs not read); 0: V2 has a variable; 1: k=0; 2: k=1, goal only
		Sel sn; sn.win=-1; sn.k=0; sn.s1=0.0; sn.s2=0.0;
		if (rc_ok) {
			if (sel2.win!=-1) act_case=0;
			else {
				act_case = (sel2.k==0) ? 1 : 2;
				double max=0.0;
				for (int j=0; j<n; j++) {
					if (elig[j] && V2[j] > eps[j] && (j!=goal_var || y_ok)) {
						sn.k++;
						if (V2[j] > max) { sn.s2=max; max=V2[j]; sn.win=j; }
						else if (V2[j] > sn.s2) sn.s2=V2[j];
					}
				}
				sn.s1=max;
				if (sn.k==1 && sn.win==goal_var) sn.win=-1;
			}
		}
		const int pred = act_case==0 ? sel2.win : (act_case>0 ? sn.win : -2);

		int n_above=0, n_x_above=0, n_x_linr=0, n_x_linr_above=0;
		double max_linr_ratio=NAN, max_x_ratio=NAN, y_ratio=NAN, rho_max=NAN, rho_linr_max=NAN;
		for (int j=0; j<n; j++) {
			if (!elig[j]) continue;
			const double ratio = eps[j]>0 ? V2[j]/eps[j] : NAN;
			const bool above = V2[j] > eps[j];
			if (above) n_above++;
			if (j==goal_var) y_ratio = ratio;
			else {
				if (above) n_x_above++;
				max_x_ratio = std::fmax(max_x_ratio, ratio);
				if (linr[j]) {
					n_x_linr++;
					if (above) n_x_linr_above++;
					max_linr_ratio = std::fmax(max_linr_ratio, ratio);
					rho_linr_max = std::fmax(rho_linr_max, rho_u[j]);
				}
			}
			rho_max = std::fmax(rho_max, rho_u[j]);
		}
		const int n2_win_linr = (sn.win>=0 && sn.win!=goal_var) ? (int) linr[sn.win] : -1;

		fprintf(fv2n, "%ld,%ld,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%.17g,%.17g,%d",
				dec, bis_row, m, R, v2n_on?1:0, lvar, lvar_fin, rc_ok?1:0, sel2.win, sel2.k, act_case,
				sn.win, sn.k, sn.s1, sn.s2, pred);
		fprintf(fv2n, ",%d,%d,%d,%d,%.17g,%.17g,%.17g,%d,%.17g,%.17g\n",
				n_above, n_x_above, n_x_linr, n_x_linr_above, max_linr_ratio, max_x_ratio, y_ratio, n2_win_linr,
				rho_max, rho_linr_max);

		if (dec < var_first || (var_every>0 && dec % var_every == 0) || forced_var.count(dec)) {
			for (int j=0; j<n; j++)
				fprintf(fv2nvar, "%ld,%d,%d,%.17g,%.17g,%.17g,%.17g,%.17g,%d,%.17g\n",
						dec, j, (int) elig[j], box[j].diam(), V2[j], S[j], eps[j],
						eps[j]>0 ? V2[j]/eps[j] : NAN, (int) linr[j], rho_u[j]);
		}
	}

	dec++;
}

} // namespace ibex
