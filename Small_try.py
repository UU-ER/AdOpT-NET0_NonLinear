import json
from pathlib import Path
import os
import pandas as pd
import numpy as np

import adopt_net0 as adopt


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

# Set solver to SCIP
configuration["solveroptions"]["solver"]["value"] = "scip"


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
#networks["existing"] = ["hydrogenPipelineOnshore_lowP"]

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

# Use the templates, fill and save them to the respective directory
# Connection
connection = pd.read_csv(input_data_path / "period1" / "network_topology" / "new" / "connection.csv", sep=";", index_col=0)
connection.loc["Production", "Industrial"] = 1
connection.to_csv(input_data_path / "period1" / "network_topology" / "new" / "hydrogenPipelineOnshore_lowP" / "connection.csv", sep=";")
print("Connection:", connection)

# Delete the template
os.remove(input_data_path / "period1" / "network_topology" / "new" / "connection.csv")

# Distance
distance = pd.read_csv(input_data_path / "period1" / "network_topology" / "new" / "distance.csv", sep=";", index_col=0)
distance.loc["Production", "Industrial"] = 10000
distance.loc["Industrial", "Production"] = 10000
distance.to_csv(input_data_path / "period1" / "network_topology" / "new" / "hydrogenPipelineOnshore_lowP" / "distance.csv", sep=";")
print("Distance:", distance)

# Delete the template
os.remove(input_data_path / "period1" / "network_topology" / "new" / "distance.csv")

# Delete the max_size_arc template
os.remove(input_data_path / "period1" / "network_topology" / "new" / "size_max_arcs.csv")

adopt.copy_network_data(input_data_path)

# Read hourly data from Excel (Examplary demand profiles are provided with the package)

Production_hourly_data = pd.read_excel(input_data_path / "data/data_network_Production.xlsx", header=0, nrows=6)
Industrial_hourly_data = pd.read_excel(input_data_path / "data/data_network_Industrial.xlsx", header=0, nrows=6)

# Save the hourly data to the carrier's file in the case study folder
# electricity demand and price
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
hydrogen_GenProd_pressure ={}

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
    # Set import limits/cost
    # Set import limits/cost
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
adopt.fill_carrier_data(input_data_path, value_or_data=0, columns=['Import limit'], carriers=['hydrogen'], nodes=['Industrial'])


# Set import limits/cost
# adopt.fill_carrier_data(input_data_path, value_or_data=10, columns=['Import limit'], carriers=['hydrogen'], nodes=['Industrial'])


# Define climate data
print("\n" + "="*60)
print("Loading climate data...")
print("="*60)
adopt.load_climate_data_from_api(input_data_path)
print("✓ Climate data loaded successfully")

print("\n" + "="*60)
print("Creating ModelHub and reading data...")
print("="*60)
try:
    m = adopt.ModelHub()
    print("✓ ModelHub created")

    m.read_data(input_data_path)
    print("✓ Data read successfully")

    print("\n" + "="*60)
    print("Starting optimization with SCIP...")
    print("="*60)
    m.quick_solve()
    print("\n✓ Optimization completed successfully!")

except Exception as e:
    print(f"\n✗ ERROR OCCURRED: {e}")
    import traceback
    print("\nFull traceback:")
    traceback.print_exc()

    # Additional diagnostics
    print("\n" + "="*60)
    print("DIAGNOSTICS")
    print("="*60)
    print(f"Error type: {type(e).__name__}")
    print(f"Error message: {str(e)}")

    # Check if it's a solver issue
    if "scip" in str(e).lower():
        print("\n⚠ This appears to be a SCIP-related error.")
        print("Verifying SCIP availability...")
        from pyomo.environ import SolverFactory
        import sys
        solver_path = sys.prefix + r"\Library\bin\scip.exe"
        import os
        print(f"SCIP path exists: {os.path.exists(solver_path)}")
        print(f"SCIP path: {solver_path}")

    raise
