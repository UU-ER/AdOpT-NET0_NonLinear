from pyomo.environ import *

m = ConcreteModel()
m.x = Var(bounds=(0,10))
m.y = Var(within=Binary)
m.obj = Objective(expr=(m.x - 4)**2 + 2*m.y, sense=minimize)
m.c1 = Constraint(expr=m.x >= 2*m.y)

solver_path = r"C:\Users\Masse007\.conda\envs\AdOpT-NET0_NonLinear-main\Library\bin\scip.exe"
solver = SolverFactory('scip', executable=solver_path)

result = solver.solve(m, tee=True)

print("Solver status:", result.solver.status)
print("Termination:", result.solver.termination_condition)
print(f"x = {m.x.value:.3f}, y = {m.y.value}")
