from pyscipopt import Model
import maingopy as mg
def scip(build, name):
    m=Model(); m.hideOutput(); m.setParam('limits/time',60); x=build(m); m.optimize()
    st=m.getStatus(); 
    print(f"SCIP {name}: status={st}", end=' ')
    if m.getNSols(): print('obj=%.10g'%m.getObjVal(), 'x=',[('%.10g'%m.getVal(v)) for v in x], 'dual bound=%.10g'%m.getDualbound())
    else: print()
# T1: min -x  s.t. x^2 <= 1e-12, x in [-1,1]. True opt: -1e-6
def t1(m):
    x=m.addVar('x',lb=-1,ub=1); m.addCons(x*x<=1e-12); m.setObjective(-x); return [x]
scip(t1,'T1 min -x, x^2<=1e-12')
# T2: x^2+y^2=1, x+y=1.4142140 (infeasible by 4.4e-7); min x
def t2(m):
    x=m.addVar('x',lb=-2,ub=2); y=m.addVar('y',lb=-2,ub=2); m.addCons(x*x+y*y==1); m.addCons(x+y==1.4142140); m.setObjective(x); return [x,y]
scip(t2,'T2 circle-line infeasible by 4e-7')
# T3: min x s.t. (x-1)^2 <= 1e-10 ... true opt 1-1e-5
def t3(m):
    x=m.addVar('x',lb=-5,ub=5); m.addCons((x-1)*(x-1)<=1e-10); m.setObjective(x); return [x]
scip(t3,'T3 min x, (x-1)^2<=1e-10 (true 0.99999)')
