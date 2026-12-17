//============================================================================
//                                  I B E X
// File        : ibex_LSmearDualLog.h
// License     : See the LICENSE file
// Created     : Dec 2026 (experimental branch exp/lsmear-f2, diagnostic F2a)
//============================================================================

#ifndef __IBEX_LSMEAR_DUAL_LOG_H__
#define __IBEX_LSMEAR_DUAL_LOG_H__

#include "ibex_IntervalMatrix.h"
#include "ibex_IntervalVector.h"
#include "ibex_Vector.h"
#include "ibex_LPSolver.h"

#include <cstdio>
#include <set>
#include <string>
#include <vector>

namespace ibex {

/**
 * \ingroup bisector
 *
 * \brief Passive recorder of the dual solution of the LSmear LP (experimental, F2a).
 *
 * Called by LSmear::var_to_bisect each time its LP was solved optimally with at least
 * two non-zero constraint multipliers (i.e. each time LSmear computes scores).
 *
 * It only READS what LSmear and the LP solver already have (row duals, reduced costs,
 * basis status, LP rows, interval Jacobian, box) and computes, for every candidate
 * variable, the original LSmear score and three alternative scores that are NEVER used
 * to decide anything:
 *   V1 = w |pi_row_j + sum_i pi_i J_ij|            (original LSmear score)
 *   V0 = w |sum_i pi_i J_ij|                       (all the bound multiplier on the column copy)
 *   V2 = w |pi_row_j + r_j + sum_i pi_i J_ij|      (full bound multiplier, r_j = reduced cost)
 *   V3 = w |sum_i pi_i (J_ij - a_ij)|              (weighted non-linearity only)
 *   Sid= w |c_j - r_j + sum_i pi_i (J_ij - a_ij)|  (identity prediction of V1)
 * with w = diam(x_j), a_ij the LP row coefficients and mag() of the interval.
 *
 * Files (prefix + suffix):
 *   .dec.csv   one row per recorded decision (all of them)
 *   .var.csv   one row per (decision, variable) for a systematic sample of decisions
 *   .raw.jsonl the complete LP and Jacobian for a smaller systematic sample
 *
 * It never evaluates a function, never contracts, never modifies the LP and never uses
 * the random number generator. Disabled by default (LSmear holds a NULL pointer).
 */
class LSmearDualLog {
public:
	/**
	 * \param prefix     output files prefix
	 * \param var_every  per-variable rows for decisions d with d % var_every == 0 ...
	 * \param var_first  ... or d < var_first
	 * \param raw_every  complete LP for decisions d with d % raw_every == 0 ...
	 * \param raw_first  ... or d < raw_first
	 */
	LSmearDualLog(const std::string& prefix, long var_every=10, long var_first=100,
			long raw_every=1000, long raw_first=5);

	~LSmearDualLog();

	/**
	 * \brief Record one LSmear decision.
	 *
	 * \param lp        the LSmear LP solver, just after an optimal solve
	 * \param goal_var  index of y
	 * \param nb_lctrs  number of LP rows created for each constraint (0, 1 or 2)
	 * \param J         interval Jacobian on the box (the one used by the scores)
	 * \param box       current box
	 * \param dual      LSmear dual vector (bound rows, then aggregated constraint duals)
	 * \param elig      eligibility of each variable (LSmear size filter)
	 * \param y_ok      LP minimum > y.lb (condition for y to be a candidate)
	 * \param lvar      variable actually chosen by LSmear (-1 = fallback)
	 * \param bis_row   index of the bisection in the BisectionLog (-1 if none)
	 */
	/*
	 * lvar: decision of the first pass of LSmear (-1: no usable variable).
	 * lvar_fin (F4): decision of LSmear after the V2-N second pass, if any (-1: SSR fallback).
	 * v2n_on (F4): whether V2-N is active in this run.
	 * The files .dec/.var/.raw only use lvar (unchanged since F2a). The files .v2n.csv and
	 * .v2nvar.csv (F4) hold an independent, passive computation of the V2-N threshold and
	 * second pass, written in every run (any arm).
	 */
	void record(const LPSolver& lp, int goal_var, const std::vector<int>& nb_lctrs,
			const IntervalMatrix& J, const IntervalVector& box, const Vector& dual,
			const std::vector<char>& elig, bool y_ok, int lvar, long bis_row,
			int lvar_fin, bool v2n_on);

	/** \brief Number of recorded decisions. */
	long nb_decisions() const;

	/**
	 * \brief (Experimental, F5-1) Also write the per-variable rows (.var.csv and .v2nvar.csv) of
	 * decision number d, in addition to the systematic sample. Only changes which rows are
	 * written: the values written, the other files and the search are unchanged.
	 */
	void force_var_rows(long d);

private:
	LSmearDualLog(const LSmearDualLog&); // forbidden

	FILE* fdec;
	FILE* fvar;
	FILE* fraw;
	FILE* fv2n;    // (F4)
	FILE* fv2nvar; // (F4)
	char* buf_dec;
	char* buf_var;
	char* buf_v2n;
	char* buf_v2nvar;
	long var_every, var_first, raw_every, raw_first;
	long dec;
	std::set<long> forced_var; // (F5-1) decisions whose per-variable rows are always written
};

inline long LSmearDualLog::nb_decisions() const { return dec; }

inline void LSmearDualLog::force_var_rows(long d) { forced_var.insert(d); }

} // namespace ibex

#endif // __IBEX_LSMEAR_DUAL_LOG_H__
