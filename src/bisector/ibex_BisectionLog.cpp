//============================================================================
//                                  I B E X
// File        : ibex_BisectionLog.cpp
// License     : See the LICENSE file
// Created     : Dec 2026 (experimental branch exp/lsmear-lbhist)
//============================================================================

#include "ibex_BisectionLog.h"
#include "ibex_Exception.h"

#include <cmath>

namespace ibex {

void BisectionLog::ChildOutcome::reset() {
	id=-1;
	status=-1;
	ymax=NAN;
	lb_ctc=NAN;
	lb=NAN;
	loup_before=NAN;
	loup_after=NAN;
}

BisectionLog::BisectionLog(const std::string& filename) : rows(0), no_bisectable(0) {
	file = fopen(filename.c_str(), "w");
	if (!file) ibex_error("[BisectionLog] cannot open the log file");
	// large buffer: one disk write every ~4MB
	filebuf = new char[1<<22];
	setvbuf(file, filebuf, _IOFBF, 1<<22);

	fprintf(file, "row,node,depth,var,path,lp_status,lp_nb_mult,score_kind,nb_cand");
	for (int k=1; k<=MAX_TOP; k++) fprintf(file, ",v%d,s%d", k, k);
	fprintf(file, ",var_diam,max_diam_x,y_lb,y_ub,loup,uplo");
	const char* side[2] = { "L", "R" };
	for (int k=0; k<2; k++)
		fprintf(file, ",%s_id,%s_status,%s_ymax,%s_lb_ctc,%s_lb,%s_loup_before,%s_loup_after",
				side[k], side[k], side[k], side[k], side[k], side[k], side[k]);
	fprintf(file, "\n");

	begin_decision();
	child[0].reset();
	child[1].reset();
}

BisectionLog::~BisectionLog() {
	fclose(file);
	delete[] filebuf;
}

void BisectionLog::begin_decision() {
	path = PATH_UNKNOWN;
	lp_status = -1;
	lp_nb_mult = -1;
	begin_scores(SCORE_NONE);
}

void BisectionLog::set_path(int p) {
	path = p;
}

void BisectionLog::set_lp_status(int status) {
	lp_status = status;
}

void BisectionLog::set_lp_nb_mult(int k) {
	lp_nb_mult = k;
}

void BisectionLog::begin_scores(int kind) {
	score_kind = kind;
	nb_cand = 0;
	nb_top = 0;
}

void BisectionLog::add_score(int v, double score) {
	nb_cand++;
	// insertion in the list sorted by decreasing score. A new score is placed after
	// equal scores: like the Smear loops (strict '>'), the first variable wins ties.
	int pos = nb_top;
	while (pos>0 && top_score[pos-1] < score) pos--;
	if (pos >= MAX_TOP) return;
	int last = (nb_top < MAX_TOP) ? nb_top : MAX_TOP-1;
	for (int k=last; k>pos; k--) {
		top_var[k] = top_var[k-1];
		top_score[k] = top_score[k-1];
	}
	top_var[pos] = v;
	top_score[pos] = score;
	if (nb_top < MAX_TOP) nb_top++;
}

void BisectionLog::set_parent(long id, unsigned int depth, const IntervalVector& box, int goal_var,
		int bisected_var, double loup_, double uplo_) {
	parent_id = id;
	parent_depth = depth;
	var = bisected_var;
	var_diam = box[bisected_var].diam();
	max_diam_x = 0;
	for (int i=0; i<box.size(); i++)
		if (i!=goal_var && box[i].diam() > max_diam_x) max_diam_x = box[i].diam();
	y_lb = box[goal_var].lb();
	y_ub = box[goal_var].ub();
	loup = loup_;
	uplo = uplo_;
	child[0].reset();
	child[1].reset();
}

void BisectionLog::set_child(int k, const ChildOutcome& out) {
	child[k] = out;
}

void BisectionLog::write_row() {
	fprintf(file, "%ld,%ld,%u,%d,%d,%d,%d,%d,%d", rows, parent_id, parent_depth, var, path, lp_status, lp_nb_mult, score_kind, nb_cand);
	for (int k=0; k<MAX_TOP; k++) {
		if (k<nb_top) fprintf(file, ",%d,%.17g", top_var[k], top_score[k]);
		else fprintf(file, ",-1,nan");
	}
	fprintf(file, ",%.17g,%.17g,%.17g,%.17g,%.17g,%.17g", var_diam, max_diam_x, y_lb, y_ub, loup, uplo);
	for (int k=0; k<2; k++) {
		const ChildOutcome& c=child[k];
		fprintf(file, ",%ld,%d,%.17g,%.17g,%.17g,%.17g,%.17g",
				c.id, c.status, c.ymax, c.lb_ctc, c.lb, c.loup_before, c.loup_after);
	}
	fprintf(file, "\n");
	rows++;
}

} // end namespace ibex
