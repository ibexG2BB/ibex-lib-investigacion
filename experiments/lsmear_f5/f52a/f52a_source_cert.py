"""F5-2a, enmienda A3: certificado de infactibilidad del MODELO FUENTE, obtenido solo del texto del archivo .nl.

Independiente de la ASL, del lector de IBEX y de IBEX:
- lee el formato .nl de texto ('g'): cotas (b), lados derechos (r), partes lineales (J), partes no lineales (C) y
  variables definidas (V);
- evalúa por intervalos cada cuerpo de restricción sobre la caja de las variables;
- usa aritmética racional EXACTA (fractions.Fraction sobre los números decimales del archivo), sin redondeo. La
  extensión natural por intervalos es una envolvente rigurosa del rango del cuerpo.

Si la envolvente [lo, hi] no corta el conjunto exigido por la restricción (= c, <= u, >= l o el rango [l, u]),
con una holgura mayor que 1e-6 * max(1, |cota|, |lo|, |hi|), la restricción es infactible en toda la caja:
**certificado de defecto del modelo fuente**. La holgura deja un margen enorme frente al redondeo decimal→double con
el que la ASL lee el archivo.

Operadores admitidos: + - * / (si el denominador no contiene 0), menos unario, sumlist, abs, min, max, cuadrado y
potencia entera no negativa, más las variables definidas. Con cualquier otro operador (trascendentes, potencias
reales...) esa restricción queda «no evaluable»: no hay certificado, lo que NO significa que sea factible.
Nunca corrige ninguna restricción.

usage (from the repository root):
  python3 -I experiments/lsmear_f5/f52a/f52a_source_cert.py <out.tsv> <name> [<name> ...]
  python3 -I experiments/lsmear_f5/f52a/f52a_source_cert.py <out.tsv> --nl <file.nl> [...]  (pruebas)
Escribe una fila por restricción certificada y una fila resumen por instancia.
"""
import os
import sys
from fractions import Fraction

INF = float('inf')
COCO = 'benchs/optim/coconutbenchmark-library2'
REL_MARGIN = Fraction(1, 10 ** 6)


class NotEvaluable(Exception):
    pass


def F(s):
    return Fraction(s)          # exact value of the decimal string


def mul(a, b):
    if a == 0 or b == 0: return Fraction(0)        # interval-endpoint convention 0 * inf = 0
    return a * b


def imul(x, y):
    p = [mul(a, b) for a in x for b in y]
    return (min(p), max(p))


def iadd(x, y):
    return (x[0] + y[0], x[1] + y[1])


def ineg(x):
    return (-x[1], -x[0])


def iabs(x):
    if x[0] >= 0: return x
    if x[1] <= 0: return ineg(x)
    return (Fraction(0), max(-x[0], x[1]))


def ipow(x, k):
    if k == 0: return (Fraction(1), Fraction(1))
    if k % 2 == 1: return (x[0] ** k, x[1] ** k)          # monotone; (+-inf) ** k keeps its sign
    a = iabs(x)
    return (a[0] ** k, a[1] ** k)


def idiv(x, y):
    if y[0] <= 0 <= y[1]: raise NotEvaluable('división por un intervalo que contiene 0')
    inv = (Fraction(1) / y[1] if y[1] != INF else Fraction(0), Fraction(1) / y[0] if y[0] != -INF else Fraction(0))
    return imul(x, inv)


class NL:
    def __init__(self, path):
        self.lines = [l.rstrip('\n') for l in open(path)]
        if not self.lines or not self.lines[0].startswith('g'):
            raise NotEvaluable('no es un .nl de texto (g)')
        h = self.lines[1].split('#')[0].split()
        self.n_var, self.n_con = int(h[0]), int(h[1])
        self.pos = 10
        self.C, self.J, self.V, self.r, self.b = {}, {}, {}, [], []
        self.parse()

    def tok(self):
        line = self.lines[self.pos].split('#')[0].strip(); self.pos += 1
        return line

    def expr(self):
        """Prefix expression -> nested tuples."""
        t = self.tok()
        k, rest = t[0], t[1:].split()
        if k == 'n': return ('n', F(rest[0]))
        if k == 'v': return ('v', int(rest[0]))
        if k == 'o':
            op = int(rest[0])
            # the tree is built for every operator of known arity; ev() decides what can be evaluated
            if op in (54, 11, 12, 59, 60, 61, 74, 75):
                n = int(self.tok()); return ('o', op, [self.expr() for _ in range(n)])
            if op in (0, 1, 2, 3, 4, 5, 6, 48, 55, 56, 57, 58, 76, 78, 73) or 20 <= op <= 33 or 62 <= op <= 64 \
                    or 66 <= op <= 69:
                return ('o', op, [self.expr(), self.expr()])
            if op in (13, 14, 15, 16, 34, 77) or 37 <= op <= 53:
                return ('o', op, [self.expr()])
            if op in (35, 65, 72):
                return ('o', op, [self.expr(), self.expr(), self.expr()])
            raise NotEvaluable(f'operador o{op} de aridad desconocida: no se puede leer el archivo')
        raise NotEvaluable(f'token {t!r} no admitido')

    def parse(self):
        L = self.lines
        while self.pos < len(L):
            t = L[self.pos].split('#')[0].split()
            if not t: self.pos += 1; continue
            k = t[0][0]; self.pos += 1
            if k == 'C':
                self.C[int(t[0][1:])] = self.expr()
            elif k == 'V':
                i, nlin = int(t[0][1:]), int(t[1])
                lin = []
                for _ in range(nlin):
                    a, c = self.tok().split()[:2]; lin.append((int(a), F(c)))
                self.V[i] = (lin, self.expr())
            elif k in ('O', 'L'):
                self.expr()                                  # objective / logical constraint: not needed
            elif k == 'r':
                for _ in range(self.n_con): self.r.append(self.tok().split())
            elif k == 'b':
                for _ in range(self.n_var): self.b.append(self.tok().split())
            elif k in ('J', 'G'):
                i, n = int(t[0][1:]), int(t[1])
                terms = [self.tok().split()[:2] for _ in range(n)]
                if k == 'J': self.J[i] = [(int(a), F(c)) for a, c in terms]
            elif k in ('x', 'd'):
                for _ in range(int(t[0][1:])): self.tok()
            elif k == 'k':
                for _ in range(int(t[0][1:])): self.tok()
            elif k in ('S', 'F'):
                raise NotEvaluable(f'segmento {k} (sufijos o funciones importadas) no admitido')
            else:
                raise NotEvaluable(f'segmento {t[0]!r} desconocido')

    def box(self, i):
        t = self.b[i]; c = t[0]
        if c == '0': return (F(t[1]), F(t[2]))
        if c == '1': return (-INF, F(t[1]))
        if c == '2': return (F(t[1]), INF)
        if c == '3': return (-INF, INF)
        if c == '4': return (F(t[1]), F(t[1]))
        raise NotEvaluable(f'tipo de cota {c}')

    def var(self, i, memo):
        if i < self.n_var: return self.box(i)
        if i in memo: return memo[i]
        if i not in self.V: raise NotEvaluable(f'variable definida v{i} sin segmento V')
        lin, e = self.V[i]
        val = self.ev(e, memo)
        for j, c in lin: val = iadd(val, imul((c, c), self.var(j, memo)))
        memo[i] = val
        return val

    def ev(self, e, memo):
        if e[0] == 'n': return (e[1], e[1])
        if e[0] == 'v': return self.var(e[1], memo)
        op, args = e[1], e[2]
        if op == 0: return iadd(self.ev(args[0], memo), self.ev(args[1], memo))
        if op == 1: return iadd(self.ev(args[0], memo), ineg(self.ev(args[1], memo)))
        if op == 2: return imul(self.ev(args[0], memo), self.ev(args[1], memo))
        if op == 3: return idiv(self.ev(args[0], memo), self.ev(args[1], memo))
        if op == 16: return ineg(self.ev(args[0], memo))
        if op == 15: return iabs(self.ev(args[0], memo))
        if op == 77: return ipow(self.ev(args[0], memo), 2)
        if op == 54:
            v = (Fraction(0), Fraction(0))
            for a in args: v = iadd(v, self.ev(a, memo))
            return v
        if op in (11, 12):
            vs = [self.ev(a, memo) for a in args]
            f = min if op == 11 else max
            return (f(v[0] for v in vs), f(v[1] for v in vs))
        if op == 76 and args[1][0] == 'n' and args[1][1].denominator == 1 and args[1][1] >= 0:
            return ipow(self.ev(args[0], memo), int(args[1][1]))
        raise NotEvaluable(f'operador o{op} no admitido por el lector de certificados')

    def body(self, k):
        memo = {}
        v = self.ev(self.C[k], memo) if k in self.C else (Fraction(0), Fraction(0))
        for j, c in self.J.get(k, []): v = iadd(v, imul((c, c), self.var(j, memo)))
        return v


def required(r):
    c = r[0]
    if c == '0': return F(r[1]), F(r[2]), 'rango'
    if c == '1': return -INF, F(r[1]), '<='
    if c == '2': return F(r[1]), INF, '>='
    if c == '3': return -INF, INF, 'libre'
    if c == '4': return F(r[1]), F(r[1]), '='
    raise NotEvaluable(f'tipo de restricción {c} (complementariedad u otro)')


def fin(x):
    return abs(x) if x not in (INF, -INF) else Fraction(0)


def certify(path):
    """-> (status, rows). status: CERTIFICADO / SIN_CERTIFICADO / NO_APLICABLE: <motivo>."""
    try:
        nl = NL(path)
    except (NotEvaluable, ValueError, IndexError) as ex:
        return f'NO_APLICABLE: {ex}', [], 0, 0
    rows, n_eval = [], 0
    for k in range(nl.n_con):
        try:
            lo, hi = nl.body(k); l, u, kind = required(nl.r[k])
        except NotEvaluable:
            continue
        n_eval += 1
        tol = REL_MARGIN * max(Fraction(1), fin(l), fin(u), fin(lo), fin(hi))
        if hi < l and l - hi > tol or lo > u and lo - u > tol:
            gap = (l - hi) if hi < l else (lo - u)
            rows.append((k, kind, l, u, lo, hi, gap))
    return ('CERTIFICADO' if rows else 'SIN_CERTIFICADO'), rows, n_eval, nl.n_con


def fmt(x):
    return 'inf' if x == INF else ('-inf' if x == -INF else f'{float(x):.10g}')


def main():
    out, args = sys.argv[1], sys.argv[2:]
    paths = args[1:] if args and args[0] == '--nl' else [f'{COCO}/{n}.nl' for n in args]
    lines = ['inst\tstatus\tconstraints_evaluated\tn_con\tconstraint\tkind\tl\tu\tbody_lo\tbody_hi\tgap']
    for p in paths:
        n = os.path.basename(p)[:-3]
        st, rows, ne, nc = certify(p)
        lines.append(f'{n}\t{st}\t{ne}\t{nc}\t\t\t\t\t\t\t')
        for (k, kind, l, u, lo, hi, gap) in rows:
            lines.append(f'{n}\tCERTIFICADO\t{ne}\t{nc}\t{k}\t{kind}\t{fmt(l)}\t{fmt(u)}\t{fmt(lo)}\t{fmt(hi)}\t{fmt(gap)}')
        print(f'{n}: {st} ({ne}/{nc} restricciones evaluables; {len(rows)} certificadas)')
    open(out, 'w').write('\n'.join(lines) + '\n')


if __name__ == '__main__':
    main()
