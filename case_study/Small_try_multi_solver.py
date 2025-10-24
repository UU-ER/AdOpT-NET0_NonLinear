"""
Small_try.py with Multi-Solver Support
This version allows easy switching between GUROBI, GLPK, and SCIP solvers
"""
import json
from pathlib import Path
import os
import pandas as pd
import numpy as np
from pyomo.environ import SolverFactory

import adopt_net0 as adopt

# ========== SOLVER SELECTION ==========
# Choose your solver: "gurobi", "glpk", or "scip"
PREFERRED_SOLVER = "scip"  # Change this to your preferred solver
# ======================================

def check_solver_available(solver_name):
    """Check if a solver is available by trying to instantiate it"""
    try:
        solver = SolverFactory(solver_name)
        return solver.available()
    except:
        return False

# Check available solvers
print("=" * 60)
print("Checking available solvers...")
available_solvers = []
for solver in ['gurobi', 'glpk', 'scip']:
    if check_solver_available(solver):
        available_solvers.append(solver)
        print(f"  ✓ {solver.upper()} is available")
    else:
        print(f"  ✗ {solver.upper()} is NOT available")

print(f"\nAvailable solvers: {available_solvers}")

# Determine which solver to use
if PREFERRED_SOLVER in available_solvers:
    SOLVER_TO_USE = PREFERRED_SOLVER
    print(f"\n✓ Using preferred solver: {SOLVER_TO_USE.upper()}")
else:
    print(f"\n✗ Preferred solver '{PREFERRED_SOLVER.upper()}' not available")
    # Fallback logic
    if 'gurobi' in available_solvers:
        SOLVER_TO_USE = 'gurobi'
        print(f"→ Falling back to: {SOLVER_TO_USE.upper()}")
    elif 'glpk' in available_solvers:
        SOLVER_TO_USE = 'glpk'
        print(f"→ Falling back to: {SOLVER_TO_USE.upper()}")
    elif 'scip' in available_solvers:
        SOLVER_TO_USE = 'scip'
        print(f"→ Falling back to: {SOLVER_TO_USE.upper()}")
    else:
        print("\n" + "=" * 60)
        print("ERROR: No supported solver found!")
        print("=" * 60)
        print("\nPlease install one of the following:")
        print("  1. GLPK (easiest): Already in your PATH")
        print("     Check if 'glpsol' command works in terminal")
        print("  2. SCIP: conda install -c conda-forge pyscipopt")
        print("  3. GUROBI: Requires license + gurobipy")
        print("=" * 60)
        raise Exception("No supported solver found! Install GLPK, SCIP, or GUROBI")

print("=" * 60)
print()

# Create folder for results
results_data_path = Path("C:/Users/Masse007/Documents/Code/AdOpT-NET0_NonLinear-main/case_study/two_node_grid")
results_data_path.mkdir(parents=True, exist_ok=True)

# Create input data path and optimization templates
input_data_path = Path("C:/Users/Masse007/Documents/Code/AdOpT-NET0_NonLinear-main/case_study/two_node_grid")
input_data_path.mkdir(parents=True, exist_ok=True)

adopt.create_optimization_templates(input_data_path)

# Load json template
with open(input_data_path / "Topology.json", "r") as json_file:
    topology = json.load(json_file)
# Nodes
topology["nodes"] = ["Production", "Industrial"]
# Carriers:
topology["carriers"] = ["electricity", "hydrogen"]
# Investment periods:
topology["investment_periods"] = ["period1"]
# Save json template
with open(input_data_path / "Topology.json", "w") as json_file:
    json.dump(topology, json_file, indent=4)

# Load json template
with open(input_data_path / "ConfigModel.json", "r") as json_file:
    configuration = json.load(json_file)
# Set time aggregation settings:
configuration["optimization"]["typicaldays"]["N"]["value"] = 0
configuration["optimization"]["typicaldays"]["method"]["value"] = 1
# Set MILP gap
configuration["solveroptions"]["mipgap"]["value"] = 0.02
# Set pressure consideration
configuration["performance"]["pressure"]["pressure_on"]["value"] = 1
configuration["performance"]["pressure"]["pressure_carriers"]["value"]= ["hydrogen"]

# Set solver (using the detected solver)
configuration["solveroptions"]["solver"]["value"] = SOLVER_TO_USE
print(f"Configuring model to use solver: {SOLVER_TO_USE}")

userData_path = input_data_path / "userData"
configuration["reporting"]["save_summary_path"]["value"] = str(userData_path) + "/"
configuration["reporting"]["save_path"]["value"] = str(userData_path) + "/"

# Save json template
with open(input_data_path / "ConfigModel.json", "w") as json_file:
    json.dump(configuration, json_file, indent=4)

adopt.create_input_data_folder_template(input_data_path)

# Define node locations
node_location = pd.read_csv(input_data_path / "NodeLocations.csv", sep=';', index_col=0, header=0)
node_lon = {'Industrial':  4.66, 'Production':  4.28}
node_lat = {'Industrial': 52.01, 'Production': 51.89}
node_alt = {'Industrial': 0, 'Production': 0}
for node in ["Industrial", "Production"]:
    node_location.at[node, 'lon'] = node_lon[node]
    node_location.at[node, 'lat'] = node_lat[node]
    node_location.at[node, 'alt'] = node_alt[node]

node_location = node_location.reset_index()
node_location.to_csv(input_data_path / "NodeLocations.csv", sep=';', index=False)

adopt.show_available_technologies()

# Add required technologies for node 'Industrial'
with open(input_data_path / "period1" / "node_data" / "Industrial" / "Technologies.json", "r") as json_file:
    technologies = json.load(json_file)
technologies["new"] = ["FuelCell"]

with open(input_data_path / "period1" / "node_data" / "Industrial" / "Technologies.json", "w") as json_file:
    json.dump(technologies, json_file, indent=4)

# Add required technologies for node 'Production'
with open(input_data_path / "period1" / "node_data" / "Production" / "Technologies.json", "r") as json_file:
    technologies = json.load(json_file)
technologies["new"] = ["Electrolyzer"]

with open(input_data_path / "period1" / "node_data" / "Production" / "Technologies.json", "w") as json_file:
    json.dump(technologies, json_file, indent=4)

# Copy over technology files
adopt.copy_technology_data(input_data_path)
adopt.copy_compressor_data(input_data_path)

adopt.show_available_networks()

# Add networks
with open(input_data_path / "period1" / "Networks.json", "r") as json_file:
    networks = json.load(json_file)
networks["new"] = ["hydrogenPipelineOnshore_lowP"]

with open(input_data_path / "period1" / "Networks.json", "w") as json_file:
    json.dump(networks, json_file, indent=4)

print("New network")
# Make a new folder for the new network
os.makedirs(input_data_path / "period1" / "network_topology" / "new" / "hydrogenPipelineOnshore_lowP", exist_ok=True)

# max size arc
arc_size = pd.read_csv(input_data_path / "period1" / "network_topology" / "new" / "size_max_arcs.csv", sep=";", index_col=0)
arc_size.loc["Production", "Industrial"] = 1000
arc_size.loc["Industrial", "Production"] = 1000
arc_size.to_csv(input_data_path / "period1" / "network_topology" / "new" / "hydrogenPipelineOnshore_lowP" / "size_max_arcs.csv", sep=";")
print("Max size per arc:", arc_size)

# Connection
connection = pd.read_csv(input_data_path / "period1" / "network_topology" / "new" / "connection.csv", sep=";", index_col=0)
connection.loc["Production", "Industrial"] = 1
connection.loc["Industrial", "Production"] = 1
connection.to_csv(input_data_path / "period1" / "network_topology" / "new" / "hydrogenPipelineOnshore_lowP" / "connection.csv", sep=";")
print("Connection:", connection)

# Delete the template
os.remove(input_data_path / "period1" / "network_topology" / "new" / "connection.csv")

# Distance
distance = pd.read_csv(input_data_path / "period1" / "network_topology" / "new" / "distance.csv", sep=";", index_col=0)
distance.loc["Production", "Industrial"] = 50
distance.loc["Industrial", "Production"] = 50
distance.to_csv(input_data_path / "period1" / "network_topology" / "new" / "hydrogenPipelineOnshore_lowP" / "distance.csv", sep=";")
print("Distance:", distance)

# Delete the template
os.remove(input_data_path / "period1" / "network_topology" / "new" / "distance.csv")

# Delete the max_size_arc template
os.remove(input_data_path / "period1" / "network_topology" / "new" / "size_max_arcs.csv")

adopt.copy_network_data(input_data_path)

# Read hourly data from Excel
Production_hourly_data = pd.read_excel(input_data_path / "data/data_network_Production.xlsx", header=0, nrows=6)
Industrial_hourly_data = pd.read_excel(input_data_path / "data/data_network_Industrial.xlsx", header=0, nrows=6)

# Save the hourly data to the carrier's file in the case study folder
hourly_data = {
    'Production': Production_hourly_data,
    'Industrial': Industrial_hourly_data
}

# Read connection pressure data from Excel
Production_connection_data = pd.read_excel(input_data_path / "data/data_pressure_connections_Production.xlsx", index_col=0)
Industrial_connection_data = pd.read_excel(input_data_path / "data/data_pressure_connections_Industrial.xlsx", index_col=0)

connection_pressure_data = {
    'Production': Production_connection_data,
    'Industrial': Industrial_connection_data
}

hydrogen_demand_pressure = {}
hydrogen_export_pressure = {}
hydrogen_import_pressure = {}
hydrogen_GenProd_pressure = {}

el_demand = {}
hydrogen_demand = {}

for node in ['Production', 'Industrial']:
    el_demand[node] = hourly_data[node].iloc[:, 1]
    hydrogen_demand[node] = hourly_data[node].iloc[:, 0]

    hydrogen_demand_pressure[node] = float(connection_pressure_data[node].loc['demand', 'hydrogen'])
    hydrogen_export_pressure[node] = float(connection_pressure_data[node].loc['export', 'hydrogen'])
    hydrogen_import_pressure[node] = float(connection_pressure_data[node].loc['import', 'hydrogen'])
    hydrogen_GenProd_pressure[node] = float(connection_pressure_data[node].loc['generic_production', 'hydrogen'])

    adopt.fill_carrier_data(input_data_path, value_or_data=el_demand[node], columns=['Demand'], carriers=['electricity'], nodes=[node])
    adopt.fill_carrier_data(input_data_path, value_or_data=hydrogen_demand[node], columns=['Demand'], carriers=['hydrogen'], nodes=[node])
    adopt.fill_carrier_data(input_data_path, value_or_data=2, columns=['Import limit'], carriers=['hydrogen'], nodes=[node])
    adopt.fill_carrier_data(input_data_path, value_or_data=15, columns=['Import price'], carriers=['hydrogen'], nodes=[node])
    adopt.fill_carrier_data(input_data_path, value_or_data=10, columns=['Import price'], carriers=['electricity'], nodes=[node])

    adopt.fill_carrier_pressure_data(input_data_path, pressure_value_bar=hydrogen_demand_pressure[node],
                                     connection=['Demand'], carriers=['hydrogen'], nodes=[node])
    adopt.fill_carrier_pressure_data(input_data_path, pressure_value_bar=hydrogen_export_pressure[node],
                                     connection=['Export'], carriers=['hydrogen'], nodes=[node])
    adopt.fill_carrier_pressure_data(input_data_path, pressure_value_bar=hydrogen_import_pressure[node],
                                     connection=['Import'], carriers=['hydrogen'], nodes=[node])
    adopt.fill_carrier_pressure_data(input_data_path, pressure_value_bar=hydrogen_GenProd_pressure[node],
                                     connection=['Generic production'], carriers=['hydrogen'], nodes=[node])

adopt.fill_carrier_data(input_data_path, value_or_data=1000, columns=['Import limit'], carriers=['electricity'], nodes=['Production'])
adopt.fill_carrier_data(input_data_path, value_or_data=1000, columns=['Import limit'], carriers=['electricity'], nodes=['Industrial'])

# Define climate data
adopt.load_climate_data_from_api(input_data_path)

print()
print("=" * 60)
print(f"Starting optimization with solver: {SOLVER_TO_USE}")
print("=" * 60)
print()

m = adopt.ModelHub()
m.read_data(input_data_path)
m.quick_solve()

