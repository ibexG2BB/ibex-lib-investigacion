// F5-2a: converts an AMPL .nl file into an IBEX Minibex (.bch) file with IBEX's own AMPL reader
// (ibex_AmplInterface, copied from the historical plugin at commit fb9eb5b37 with the changes [P1]-[P4])
// and IBEX's own serializer (System::minibex(false): every number is written as its exact IEEE-754 bits).
//
// usage: nl2bch <file.nl> <out.bch> <out.json>
//
// Before converting, the .nl header is read with ASL alone, and the instance is EXCLUDED (exit code 3,
// out.json says why, no .bch is written) if it is outside what IbexOpt and this reader handle exactly:
//   objectives != 1, integer or binary variables, complementarity, logical constraints, imported functions,
//   network variables/constraints, or a constraint without finite bounds (free row).
// An operator that the reader does not implement makes the reader stop with an error (exit code != 0, 3).

#include "ibex_AmplInterface.h"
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
#include <fstream>
#include <sstream>
#include <string>
#include <vector>
#include <cctype>

using namespace std;
using namespace ibex;

struct Header {  // fields prefixed with H_ because asl.h defines macros with the plain names
	int H_n_var, H_n_con, H_n_obj, H_nlc, H_nlo, H_nbv, H_niv, H_nlvbi, H_nlvci, H_nlvoi, H_n_cc, H_n_lcon, H_nfunc, H_nwv, H_nlnc, H_lnc;
	int H_como, H_comc, H_comb, H_como1, H_comc1;
	int H_objtype;
	int H_n_eq, H_n_le, H_n_ge, H_n_range, H_n_free;
	double H_max_abs_bound;
	int H_read_err;
};

static string jstr(const string& s) { string r="\""; for (char c : s) { if (c=='"'||c=='\\') r+='\\'; r+=c; } return r+"\""; }

int main(int argc, char** argv) {
	if (argc != 4) { fprintf(stderr, "usage: %s <file.nl> <out.bch> <out.json>\n", argv[0]); return 1; }
	string nlfile = argv[1], bch = argv[2], js = argv[3];

	// ---------- 1. header and bounds with ASL alone (independent of the reader) ----------
	Header h;
	{
		ASL* asl = ASL_alloc(ASL_read_fg);
		char* stub = strdup(nlfile.c_str());
		FILE* nl = jac0dim(stub, (fint) strlen(stub));
		h.H_n_var=n_var; h.H_n_con=n_con; h.H_n_obj=n_obj; h.H_nlc=nlc; h.H_nlo=nlo; h.H_nbv=nbv; h.H_niv=niv;
		h.H_nlvbi=nlvbi; h.H_nlvci=nlvci; h.H_nlvoi=nlvoi; h.H_n_cc=n_cc; h.H_n_lcon=n_lcon; h.H_nfunc=nfunc; h.H_nwv=nwv;
		h.H_nlnc=nlnc; h.H_lnc=lnc; h.H_como=como; h.H_comc=comc; h.H_comb=comb; h.H_como1=como1; h.H_comc1=comc1;
		int rd = fg_read(nl, ASL_return_read_err);   // F5-2a amendment A1: the return code is checked
		h.H_read_err = rd;
		h.H_objtype = n_obj>0 ? objtype[0] : -1;
		h.H_n_eq=h.H_n_le=h.H_n_ge=h.H_n_range=h.H_n_free=0; h.H_max_abs_bound=0;
		for (int i=0; i<n_con; i++) {
			double lb = Urhsx ? LUrhs[i] : LUrhs[2*i], ub = Urhsx ? Urhsx[i] : LUrhs[2*i+1];
			bool fl = lb > negInfinity, fu = ub < Infinity;
			if (fl && fu && lb==ub) h.H_n_eq++; else if (fl && fu) h.H_n_range++; else if (fl) h.H_n_ge++; else if (fu) h.H_n_le++; else h.H_n_free++;
		}
		for (int j=0; j<n_var; j++) {
			double lb = Uvx ? LUv[j] : LUv[2*j], ub = Uvx ? Uvx[j] : LUv[2*j+1];
			if (lb > negInfinity && fabs(lb) > h.H_max_abs_bound) h.H_max_abs_bound = fabs(lb);
			if (ub < Infinity && fabs(ub) > h.H_max_abs_bound) h.H_max_abs_bound = fabs(ub);
		}
		ASL_free(&asl);
	}

	vector<string> why;
	if (h.H_read_err != 0) why.push_back("la ASL no puede leer el archivo (fg_read devuelve " + to_string(h.H_read_err) + ")");
	if (h.H_n_obj != 1) why.push_back("objetivos=" + to_string(h.H_n_obj));
	if (h.H_nbv + h.H_niv + h.H_nlvbi + h.H_nlvci + h.H_nlvoi > 0) why.push_back("variables enteras o binarias");
	if (h.H_n_cc > 0) why.push_back("restricciones de complementariedad");
	if (h.H_n_lcon > 0) why.push_back("restricciones lógicas");
	if (h.H_nfunc > 0) why.push_back("funciones importadas");
	if (h.H_nwv > 0 || h.H_lnc > 0 || h.H_nlnc > 0) why.push_back("variables o restricciones de red");
	if (h.H_n_free > 0) why.push_back("restricciones sin cotas finitas");

	ostringstream o;
	o << "{\"nl\":" << jstr(nlfile) << ",\"n_var\":" << h.H_n_var << ",\"n_con\":" << h.H_n_con << ",\"n_obj\":" << h.H_n_obj
	  << ",\"nlc\":" << h.H_nlc << ",\"nlo\":" << h.H_nlo << ",\"objtype\":" << h.H_objtype
	  << ",\"n_int\":" << (h.H_nbv+h.H_niv+h.H_nlvbi+h.H_nlvci+h.H_nlvoi) << ",\"n_cc\":" << h.H_n_cc << ",\"n_lcon\":" << h.H_n_lcon
	  << ",\"nfunc\":" << h.H_nfunc << ",\"n_defvar\":" << (h.H_como+h.H_comc+h.H_comb+h.H_como1+h.H_comc1)
	  << ",\"n_eq\":" << h.H_n_eq << ",\"n_le\":" << h.H_n_le << ",\"n_ge\":" << h.H_n_ge << ",\"n_range\":" << h.H_n_range
	  << ",\"n_free\":" << h.H_n_free;
	char buf[64]; snprintf(buf, sizeof buf, "%.17g", h.H_max_abs_bound); o << ",\"max_abs_bound\":" << buf;

	if (!why.empty()) {
		o << ",\"status\":\"EXCLUIDA\",\"motivo\":" << jstr([&]{ string s; for (size_t i=0;i<why.size();i++) s += (i? "; ":"") + why[i]; return s; }()) << "}\n";
		ofstream(js) << o.str();
		return 3;
	}

	// ---------- 2. conversion with IBEX's reader and serializer ----------
	AmplInterface interface(nlfile);
	System sys(interface);
	{
		ofstream out(bch);
		out << "/* " << nlfile.substr(nlfile.find_last_of('/')+1) << ": converted from AMPL .nl by experiments/lsmear_f5/f52a/nl2bch"
		    << " (IBEX AmplInterface fb9eb5b37 + F5-2a [P1]-[P4], System::minibex(false) + [P5] log->ln). */\n";
		// F5-2a [P5]: IBEX 2.8.8's ExprPrinter writes the natural logarithm as "log(" (ibex_ExprPrinter.cpp:121)
		// but the Minibex lexer only knows "ln" (lexer.l:59), so the text would not parse. Every token "log("
		// (not preceded by a letter, digit or '_') is written as "ln(". No other printed name differs from the lexer.
		string mb = sys.minibex(false), fixed;
		for (size_t i=0; i<mb.size(); i++) {
			bool tok = mb.compare(i, 4, "log(") == 0 && (i == 0 || !(isalnum((unsigned char) mb[i-1]) || mb[i-1] == '_'));
			if (tok) { fixed += "ln("; i += 3; } else fixed += mb[i];
		}
		// F5-2a amendment A1 [P6]: for a system without constraints, System::minibex writes "minimize ...; end",
		// but the Minibex grammar (parser.yc:216-220) only accepts "end" after a "constraints" block.
		// The trailing "end" is removed (an empty constraint block is equivalent).
		if (sys.nb_ctr == 0) {
			size_t e = fixed.rfind("end");
			if (e != string::npos && fixed.find_first_not_of(" \n\r\t", e+3) == string::npos) fixed.erase(e);
		}
		out << fixed << "\n";
	}
	o << ",\"status\":\"CONVERTIDA\",\"ibex_nb_var\":" << sys.nb_var << ",\"ibex_nb_ctr\":" << sys.nb_ctr << "}\n";
	ofstream(js) << o.str();
	return 0;
}
