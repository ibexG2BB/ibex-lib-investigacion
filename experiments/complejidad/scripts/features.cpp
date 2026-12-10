// Extrae características estructurales de una instancia Minibex de optimización.
// Uso: features archivo.bch  ->  imprime "nvar,nctr,neq,dag_obj,dag_ctrs"
#include "ibex.h"
#include <iostream>
using namespace ibex;

int main(int argc, char** argv) {
	if (argc < 2) { std::cerr << "uso: features file.bch\n"; return 1; }
	try {
		System sys(argv[1]);
		int neq = 0;
		for (int i = 0; i < sys.nb_ctr; i++)
			if (sys.ctrs[i].op == EQ) neq++;
		int dag_obj  = sys.goal ? sys.goal->nb_nodes() : 0;
		int dag_ctrs = sys.nb_ctr > 0 ? sys.f_ctrs.nb_nodes() : 0;
		std::cout << sys.nb_var << "," << sys.nb_ctr << "," << neq << ","
		          << dag_obj << "," << dag_ctrs << std::endl;
	} catch (ibex::Exception& e) {
		std::cerr << "error al leer " << argv[1] << std::endl;
		return 2;
	}
	return 0;
}
