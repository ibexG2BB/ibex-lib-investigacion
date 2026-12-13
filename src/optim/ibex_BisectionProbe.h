//============================================================================
//                                  I B E X
// File        : ibex_BisectionProbe.h
// License     : See the LICENSE file
//============================================================================
//
// EXPERIMENTAL (branch exp/lsmear-e2): hook used to study, without changing the
// search, what would have happened with another bisection (counterfactual
// probes). Not used by IBEX itself: the optimizer only calls it when one is
// attached (pointer NULL by default).
//
//============================================================================

#ifndef __IBEX_BISECTION_PROBE_H__
#define __IBEX_BISECTION_PROBE_H__

#include "ibex_Cell.h"

#include <utility>

namespace ibex {

class Optimizer;

/**
 * \ingroup optim
 *
 * \brief Observer called at each bisection of the Optimizer (experimental).
 *
 * The call happens after the bisector has split the cell and before the two
 * new cells are handled (contracted, upper-bounded, pushed). An implementation
 * must leave the search unchanged: it must not modify the optimizer, the parent
 * cell, the new cells nor any state they depend on (contractors, random
 * generator, ...). It may for instance work in a copy of the process (fork).
 */
class BisectionProbe {
public:
	/**
	 * \param o        - the optimizer (read only)
	 * \param parent   - the cell that has just been bisected (read only)
	 * \param children - the two cells produced by the bisector (read only)
	 * \param ymax     - the bound y<=ymax that the children will receive
	 *                   (POS_INFINITY if no upper bound has been found yet)
	 */
	virtual void probe(Optimizer& o, const Cell& parent,
			const std::pair<Cell*,Cell*>& children, double ymax)=0;

	virtual ~BisectionProbe() { }
};

} // end namespace ibex

#endif // __IBEX_BISECTION_PROBE_H__
