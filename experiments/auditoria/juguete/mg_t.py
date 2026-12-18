import maingopy as mg
class P(mg.MAiNGOmodel):
    def __init__(s, which): super().__init__(); s.w=which
    def get_variables(s): return [mg.OptimizationVariable(mg.Bounds(-1,1) if s.w==1 else mg.Bounds(-5,5),"x")]
    def evaluate(s,v):
        r=mg.EvaluationContainer()
        if s.w==1: r.objective=-v[0]; r.ineq=[v[0]*v[0]-1e-12]
        else: r.objective=v[0]; r.ineq=[(v[0]-1)*(v[0]-1)-1e-10]
        return r
for w in (1,3):
    p=P(w); m=mg.MAiNGO(p); m.set_option("outstreamVerbosity",0); m.set_option("writeLog",0)
    s=m.solve(); print('MAiNGO T%d'%w,s,'obj %.10g'%m.get_objective_value(),'x',m.get_solution_point(),'lb %.10g'%m.get_final_LBD())
