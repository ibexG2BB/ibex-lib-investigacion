//============================================================================
//                                  I B E X
// File        : ibex_AmplInterface.h Adapted from CouenneAmplInterface
// Author      : Jordan Ninin
// License     : See the LICENSE file
// Created     : Nov 5, 2013
// Last Update : Nov 5, 2013
//============================================================================


#ifndef __IBEX_AMPL_INTERFACE_H__
#define __IBEX_AMPL_INTERFACE_H__


#include "ibex_SystemFactory.h"
#include "ibex_Expr.h"

// F5-2a [P1]: std::unordered_map (C++11) instead of the tr1 variant, for IBEX 2.8.8 / gcc 13.
#include <unordered_map>


struct ASL;
struct expr;

namespace ibex {

class AmplInterface : public SystemFactory  {
private:

	ASL*     asl;
	std::string _nlfile;
	Variable* _x;



	std::unordered_map<int, const ExprNode*> var_data;

	bool readnl();
	bool readASLfg();
	const ExprNode& nl2expr(expr *e);
	// F5-2a [P4]: common expression (defined variable) number k >= n_var, shared by nl2expr and the linear parts
	const ExprNode& defvar(int k);
	// F5-2a [P4]: variable or defined variable referenced by a linear part
	const ExprNode& linvar(int index);


public:
	AmplInterface(std::string nlfile);

	virtual ~AmplInterface();

	bool writeSolution(double* sol, bool found);


	//static const double default_max_bound;

};

}


#endif /* IBEX_AMPLINTERFACE_H_ */
