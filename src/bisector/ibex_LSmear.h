//============================================================================
//                                  I B E X
// File        : ibex_LSmear.h
// Author      : Ignacio Araya
// License     : See the LICENSE file
// Last update : May, 25 2017
//============================================================================

#ifndef __IBEX_LSMEAR__
#define __IBEX_LSMEAR__

#include "ibex_SmearFunction.h"

#include "ibex_OptimLargestFirst.h"
#include "ibex_LPSolver.h"
#include "ibex_ExtendedSystem.h"
#include "ibex_LSmearDualLog.h"

#include <vector>

namespace ibex {

typedef enum{ LSMEAR=0, LSMEAR_MG } lsmear_mode;


/**
 * \ingroup bisector
 *
 * \brief bisector which first ponderates the constraints by using the dual
 * solution of a linear programming relaxation and then computes the impact
 * by using the Smear function heuristic.
 *
 */
class LSmear : public SmearSumRelative {

public :
	/**
	 * \brief Create the LSmear bisector. See the article:
	 * Araya, I., Neveu, B. lsmear: a variable selection strategy for interval
	 * branch and bound solvers (2017)
	 *
	 * \param lsmode	- variant (see the paper)
	 *
	 * For the parameters, see #SmearFunction::SmearFunction(ExtendedSystem&, double, double).
	 */
	LSmear (ExtendedSystem& sys,  double prec, double ratio=Bsc::default_ratio(),
			lsmear_mode lsmode=LSMEAR_MG);

	/*
	 * \brief Variant with a vector of precisions.
	 *
	 * \see #LSmear(System&, double, double, lsmear_mode)
	 */
	LSmear (ExtendedSystem& sys, const Vector& prec, double ratio=Bsc::default_ratio(),
			lsmear_mode lsmode=LSMEAR_MG);

	/*
	 * \brief Variant with an OptimLargestFirst bisector as default bisector
	 * used by default optimizer
	 */
	LSmear (ExtendedSystem& sys, double prec, OptimLargestFirst& lf,lsmear_mode lsmode=LSMEAR_MG);
/*
	 * \brief Variant with an OptimLargestFirst bisector as default bisector and a vector of precisions

	 */
	LSmear (ExtendedSystem& sys,const Vector& prec, OptimLargestFirst& lf,lsmear_mode lsmode=LSMEAR_MG);
	/**
	 * \brief Delete this.
	 */
	~LSmear();

	/**
	 * \brief Returns the variable to bisect.
	 */
	virtual int var_to_bisect(IntervalMatrix& J,const IntervalVector& box) const;

	/**
	 * \brief Computes the dual solution of the linear program mid(J).x<=0
	 *
	 * Returns OPTIMAL if the dual solution was computed successfully and UNKNOWN otherwise.
	 *
	 * \param J 	- the jacobian matrix
	 * \param x 	- the current box
	 * \param dual 	- the dual solution that will be returned
	 */
	LPSolver::Status getdual(IntervalMatrix& J,const IntervalVector& x, Vector& dual) const;

	/**
	 * \brief The linear solver
	 */
	LPSolver* mylinearsolver;

	/**
	 * \brief The lsmear variant (LSMEAR or LSMEAR_MG)
	 */
	lsmear_mode lsmode;

	/**
	 * \brief (Experimental, F2a) Attach a passive recorder of the LP dual solution.
	 *
	 * NULL (the default) disables it. The recorder only reads values: the choice of
	 * the variable is unchanged (checked by identity tests, experiments/lsmear_f2).
	 */
	void set_dual_log(LSmearDualLog* log);

	/**
	 * \brief (Experimental, F2b) Variant C1: keep the goal row in the LP of getdual()
	 * even when goal_to_consider() is false (objective equal to +-one variable).
	 *
	 * Default: false (original LSmear). Only the LP is affected: the SmearSumRelative
	 * fallback still ignores the goal in that case.
	 */
	void set_keep_goal_row(bool keep);

	/**
	 * \brief (Experimental, F3) Variant V2 ("canonical" LSmear): the score of each variable
	 * uses the full multiplier of its bound, mu_j = pi_row_j + r_j (dual of the bound row
	 * plus reduced cost of the column), instead of the bound-row dual pi_row_j alone.
	 *
	 * The LP has every bound twice (bound row and column bound) and the split of mu_j
	 * between both copies is arbitrary (experiments/lsmear_f2, F2a). Default: false
	 * (original LSmear). No extra LP is solved: the reduced costs of the LP already
	 * solved are read. Not meant to be combined with C1 (set_keep_goal_row).
	 */
	void set_canonical_v2(bool v2);

	/**
	 * \brief (Experimental, F4) Variant V2-N: when V2 (set_canonical_v2) finds no usable
	 * variable with an optimal LP, the selection is repeated with a threshold based on
	 * the rounding error of the score instead of the absolute 1e-10.
	 *
	 * First pass: V2 unchanged. Only if it returns no variable (no candidate, or the goal
	 * variable alone), a second pass keeps the same eligible variables and the same V2
	 * scores and accepts j iff V2_j > eps_j, with
	 *     eps_j = (2m + R + 10) * u * w_j * S_j,   u = 2^-53,
	 *     S_j   = |c_j| + |pi_row_j| + |r_j| + sum_{constraint rows r} |pi_r| * mag(J_{i(r) j}),
	 * m = image_dim, R = number of LP rows, w_j = diam(x_j), c = LP cost, pi = LP duals
	 * (one per row), r = reduced costs (experiments/lsmear_f4/PREREG_F4.md, section 2).
	 * Same argmax and goal-variable rule; the SmearSumRelative fallback otherwise.
	 * No extra LP is solved. Default: false. Has no effect when V2 is off.
	 */
	void set_v2_noise_floor(bool v2n);

	/*---- (Experimental, F2) passive counters: incremented only, never used to decide ----*/
	/** Calls to var_to_bisect. */
	mutable long nb_var_to_bisect = 0;
	/** Calls to getdual. */
	mutable long nb_getdual = 0;
	/** Calls to getdual where the goal row was left out of the LP because goal_to_consider() was false. */
	mutable long nb_goal_row_skips = 0;
	/** Decisions taken with the LP dual solution (no fallback). */
	mutable long nb_lp_decisions = 0;
	/** Calls to getdual where the goal row was kept only because of C1 (0 when C1 is off). */
	mutable long nb_goal_row_kept_c1 = 0;
	/** (F3) Decisions where V2 could not read the reduced costs and the SSR fallback was used (0 when V2 is off). */
	mutable long nb_v2_rc_fail = 0;
	/** (F4) Decisions where the V2-N second pass was executed (0 when V2-N is off). */
	mutable long nb_v2n_act = 0;
	/** (F4) Decisions rescued by the V2-N second pass (a variable chosen instead of the SSR fallback). */
	mutable long nb_v2n_win = 0;
	/** (F4) Rescued decisions where the chosen variable is the goal variable. */
	mutable long nb_v2n_y = 0;

protected:
	/** (Experimental, F2b) variant C1, false by default. */
	bool keep_goal_row = false;
	/** (Experimental, F3) variant V2, false by default. */
	bool canonical_v2 = false;
	/** (Experimental, F4) variant V2-N, false by default (acts only with canonical_v2). */
	bool v2_noise_floor = false;
	/** (Experimental, F2a) passive recorder, NULL by default. */
	LSmearDualLog* dlog = NULL;
	/** (Experimental, F2a) number of LP rows of each constraint in the last getdual
	 *  (filled only if dlog, or if V2-N is active: F4). */
	mutable std::vector<int> dlog_nb_lctrs;

};

/*============================================ inline implementation ============================================ */

inline void LSmear::set_dual_log(LSmearDualLog* log) {
	dlog = log;
}

inline void LSmear::set_keep_goal_row(bool keep) {
	keep_goal_row = keep;
}

inline void LSmear::set_canonical_v2(bool v2) {
	canonical_v2 = v2;
}

inline void LSmear::set_v2_noise_floor(bool v2n) {
	v2_noise_floor = v2n;
}

inline LSmear::LSmear(ExtendedSystem& sys,  double prec, double ratio, lsmear_mode lsmode) : SmearSumRelative(sys,prec,ratio),
		lsmode(lsmode) {
		  mylinearsolver = new LPSolver(sys.nb_var);
}

  inline LSmear::LSmear(ExtendedSystem& sys, double prec, OptimLargestFirst& lf, lsmear_mode lsmode) : SmearSumRelative(sys,prec,lf),
		lsmode(lsmode) {
	mylinearsolver = new LPSolver(sys.nb_var);
}

inline LSmear::LSmear(ExtendedSystem& sys, const Vector& prec, OptimLargestFirst& lf, lsmear_mode lsmode) : SmearSumRelative(sys,prec,lf),
		lsmode(lsmode) {
	mylinearsolver = new LPSolver(sys.nb_var);
}


inline LSmear::LSmear(ExtendedSystem& sys, const Vector& prec, double ratio,lsmear_mode lsmode) : SmearSumRelative(sys,prec,ratio),
		lsmode(lsmode) {
	mylinearsolver = new LPSolver(sys.nb_var);
}

} /* namespace ibex */

#endif /* __IBEX_LSMEAR__ */
