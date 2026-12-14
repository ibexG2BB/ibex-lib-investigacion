//============================================================================
//                                  I B E X
// File        : ibex_BisectionLog.h
// License     : See the LICENSE file
// Created     : Dec 2026 (experimental branch exp/lsmear-lbhist)
//============================================================================

#ifndef __IBEX_BISECTION_LOG_H__
#define __IBEX_BISECTION_LOG_H__

#include "ibex_IntervalVector.h"

#include <cstdio>
#include <string>

namespace ibex {

/**
 * \ingroup bisector
 *
 * \brief Passive recorder of bisection decisions and of their outcomes
 *        (experimental, observation only).
 *
 * One CSV row is written per bisection performed by the Optimizer:
 * - the decision (chosen variable, how it was chosen, top scores), filled by
 *   SmearFunction / LSmear during choose_var();
 * - the parent cell (id, depth, bounds), filled by the Optimizer;
 * - the outcome of each child after contract_and_bound(), filled by the Optimizer.
 *
 * The recorder only COPIES values already computed by the optimizer or the bisector.
 * It never calls a contractor, never evaluates a function and never uses the random
 * number generator, so enabling it must not change the search (this is checked by
 * identity tests, see experiments/lbhist).
 *
 * Disabled by default: the Optimizer and the bisector hold a NULL pointer.
 */
class BisectionLog {
public:

	/** \brief How the bisected variable was chosen. */
	enum Path {
		PATH_UNKNOWN       = 0, // no SmearFunction bisector, or not recorded
		PATH_LSMEAR_LP     = 1, // LSmear: dual solution of the LP (normal case)
		PATH_SSR_UNBOUNDED = 2, // LSmear fallback: unbounded box -> SmearSumRelative
		PATH_SSR_LP_FAIL   = 3, // LSmear fallback: LP status not Optimal (incl. k<2) -> SmearSumRelative
		PATH_SSR_NO_LVAR   = 4, // LSmear fallback: LP optimal but no usable variable -> SmearSumRelative
		PATH_LF_INF_DERIV  = 5, // SmearFunction fallback: infinite derivative -> LargestFirst
		PATH_LF_NO_VAR     = 6, // SmearFunction fallback: no variable or not bisectable -> LargestFirst
		PATH_SMEAR_DIRECT  = 7, // a plain Smear variant (not LSmear) chose the variable
		PATH_LSMEAR_LP_V2N = 8  // (F4) LSmear V2-N: chosen by the second pass (noise-floor threshold) instead of SSR
	};

	/** \brief Kind of the recorded scores. */
	enum ScoreKind {
		SCORE_NONE   = 0,
		SCORE_LSMEAR = 1, // |lambda_j + sum_i mu_i J_ij| * diam(x_j)   (ibex_LSmear.cpp)
		SCORE_SSR    = 2  // sum_i |J_ij| diam(x_j) / sum_k |J_ik| diam(x_k)  (SmearSumRelative)
	};

	/** \brief How a child cell ended after Optimizer::contract_and_bound(). */
	enum ChildStatus {
		CHILD_ALIVE       = 0, // pushed into the buffer
		CHILD_PRUNED_YMAX = 1, // y empty after y<=ymax, before any contraction
		CHILD_CTC_EMPTY   = 2, // emptied by the contractor (infeasible or dominated)
		CHILD_LOUP_EMPTY  = 3, // y emptied after a new loup found in this very cell
		CHILD_EPSBOX      = 4, // too small: discarded, contributes to uplo_of_epsboxes
		CHILD_OTHER_EMPTY = 5  // other emptiness (should not happen)
	};

	/** \brief Outcome of one child (filled by the Optimizer). */
	struct ChildOutcome {
		long   id;          // id of the child cell
		int    status;      // ChildStatus
		double ymax;        // upper bound imposed on y before contraction
		double lb_ctc;      // y.lb() right after ctc.contract (NaN if emptied before/by it)
		double lb;          // final y.lb() (alive or epsbox), NaN otherwise
		double loup_before; // loup when the child processing started
		double loup_after;  // loup when the child processing ended
		void reset();
	};

	/** Maximal number of (var,score) pairs kept per decision. */
	static const int MAX_TOP = 5;

	/**
	 * \brief Open the CSV file \a filename (overwritten) and write the header line.
	 */
	explicit BisectionLog(const std::string& filename);

	/** \brief Flush and close the file. */
	~BisectionLog();

	/*-------------------- decision part (bisector side) --------------------*/

	/** \brief Reset the decision record (called at the start of choose_var). */
	void begin_decision();

	/** \brief Set the decision path (see #Path). */
	void set_path(int path);

	/** \brief Path recorded so far. */
	int get_path() const;

	/** \brief Record the status of the LSmear linear program. */
	void set_lp_status(int status);

	/** \brief Record the number of non-zero constraint multipliers of an optimal LSmear LP
	 *  (LSmear turns an optimal LP with fewer than 2 into Unknown). */
	void set_lp_nb_mult(int k);

	/** \brief Start a new list of scores of the given kind (previous scores discarded). */
	void begin_scores(int kind);

	/** \brief Record the score of a candidate variable (keeps the MAX_TOP best). */
	void add_score(int var, double score);

	/*-------------------- optimizer side --------------------*/

	/**
	 * \brief Record the parent cell, just after the bisection and before the
	 * children are handled.
	 */
	void set_parent(long id, unsigned int depth, const IntervalVector& box, int goal_var,
			int bisected_var, double loup, double uplo);

	/** \brief Record the outcome of child number \a k (0=left, 1=right). */
	void set_child(int k, const ChildOutcome& out);

	/** \brief Write the current row in the file. */
	void write_row();

	/** \brief Number of rows written (= index of the bisection being recorded). */
	long nb_rows() const;

	/** \brief LP status recorded for the current decision (-1 if none). */
	int get_lp_status() const;

	/** \brief Number of scores kept for the current decision (<= MAX_TOP). */
	int nb_top_scores() const;

	/** \brief k-th best candidate of the current decision (0 = best). */
	int top_var_at(int k) const;

	/** \brief Score of the k-th best candidate of the current decision. */
	double top_score_at(int k) const;

	/** \brief Count a bisection attempt that raised NoBisectableVariableException. */
	void count_no_bisectable();

	/** \brief Number of NoBisectableVariableException. */
	long nb_no_bisectable() const;

private:
	BisectionLog(const BisectionLog&); // forbidden

	FILE* file;
	char* filebuf;
	long rows;
	long no_bisectable;

	// decision
	int path;
	int lp_status;
	int lp_nb_mult;
	int score_kind;
	int nb_cand;
	int top_var[MAX_TOP];
	double top_score[MAX_TOP];
	int nb_top;

	// parent
	long parent_id;
	unsigned int parent_depth;
	int var;
	double var_diam;
	double max_diam_x;
	double y_lb;
	double y_ub;
	double loup;
	double uplo;

	// children
	ChildOutcome child[2];
};

/*============================================ inline implementation ============================================ */

inline int BisectionLog::get_path() const { return path; }

inline long BisectionLog::nb_rows() const { return rows; }

inline int BisectionLog::get_lp_status() const { return lp_status; }

inline int BisectionLog::nb_top_scores() const { return nb_top; }

inline int BisectionLog::top_var_at(int k) const { return top_var[k]; }

inline double BisectionLog::top_score_at(int k) const { return top_score[k]; }

inline long BisectionLog::nb_no_bisectable() const { return no_bisectable; }

inline void BisectionLog::count_no_bisectable() { no_bisectable++; }

} // end namespace ibex

#endif // __IBEX_BISECTION_LOG_H__
