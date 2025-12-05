import pandas as pd
import pyomo.environ as pyo
import pyomo.gdp as gdp
import copy
from warnings import warn

# from ..genericNetworks import fitting_classes as f
from ..network import Network
from ...utilities import get_attribute_from_dict


class Fluid(Network):
    """
    Network with a fluid as carrier

    This network type resembles a network in which the carrier is a fluid.

    Fluid networks enable:
    - Energy consumption
    - Emissions due to leakage

    **Parameter declarations:**

    - ``para_send_kflow``, ``para_send_kflowDistance``, ``para_receive_kflow``,
      ``para_receive_kflowDistance``, Parameters for energy consumption at
      receiving and sending node


    **Variable declarations:**

    - For each node:

        * ``var_consumption``: Consumption of other carriers (e.g. electricity
          required for compression of a gas)

    **Arc Block declaration**

    Each arc represents a connection between two nodes, and is thus indexed by (
    node_from, node_to). For each arc, the following components are defined. Each
    variable is indexed by the timestep :math:`t` (here left out for convenience).

    - Decision Variables:

        * ``var_emissions``: emissions from transport/losses
        * If consumption at nodes exists for network:

          * ``var_consumption_send``: Consumption at sending node :math:`Consumption_{
            nodeFrom}`
          * ``var_consumption_receive``: Consumption at receiving node
            :math:`Consumption_{nodeTo}`

    - Constraint definitions:

        * Consumption at sending and receiving node:

          .. math::
            Consumption_{nodeFrom} = flow * k_{1, send} + flow * distance * k_{2, send}

          .. math::
            Consumption_{nodeTo} = flow * k_{1, receive} + flow * distance * k_{2, receive}

        * Emissions:

          .. math::
            emissions = flow * f_{emissions} + loss * f_{loss2emission}

    **Network constraint declarations**
    This part calculates variables for all respective nodes.

    - Total emissions as the sum of all arc emissions
    - Energy consumption of other carriers at each node.

    """

    def __init__(self, netw_data: dict):
        """
        Constructor

        :param dict netw_data: network data
        """
        super().__init__(netw_data)

        self.bidirectional_network = netw_data["Performance"]["bidirectional_network"]
        self.bidirectional_network_precise = get_attribute_from_dict(
            netw_data["Performance"], "bidirectional_network_precise", 1
        )
        self._calculate_energy_consumption()

    def fit_network_performance(self):
        """
        Fits network performance for fluid network (bounds and coefficients).
        """
        super(Fluid, self).fit_network_performance()

        # Emissions
        self.processed_coeff.time_independent["loss2emissions"] = self.performance_data[
            "loss2emissions"
        ]
        self.processed_coeff.time_independent["emissionfactor"] = self.performance_data[
            "emissionfactor"
        ]
        self.processed_coeff.time_independent["pressure_in"] = self.performance_data["pressure"]["hydrogen"]["inlet"]

    def _define_energyconsumption_parameters(self, b_netw):
        """
        Constructs constraints for fluid network energy consumption

        :param b_netw: pyomo network block
        :return: pyomo network block
        """
        super(Fluid, self)._define_energyconsumption_parameters(b_netw)

        # Parameters
        def init_cons_send1(para, car):
            return self.energy_consumption[car]["send"]["k_flow"]

        b_netw.para_send_kflow = pyo.Param(
            b_netw.set_consumed_carriers, domain=pyo.Reals, initialize=init_cons_send1
        )

        def init_cons_send2(para, car):
            return self.energy_consumption[car]["send"]["k_flowDistance"]

        b_netw.para_send_kflowDistance = pyo.Param(
            b_netw.set_consumed_carriers, domain=pyo.Reals, initialize=init_cons_send2
        )

        def init_cons_receive1(para, car):
            return self.energy_consumption[car]["receive"]["k_flow"]

        b_netw.para_receive_kflow = pyo.Param(
            b_netw.set_consumed_carriers,
            domain=pyo.Reals,
            initialize=init_cons_receive1,
        )

        def init_cons_receive2(para, car):
            return self.energy_consumption[car]["receive"]["k_flowDistance"]

        b_netw.para_receive_kflowDistance = pyo.Param(
            b_netw.set_consumed_carriers,
            domain=pyo.Reals,
            initialize=init_cons_receive2,
        )

        return b_netw

    def _define_non_linear_parameters(self, b_arc, b_netw):
        """
        Defines non-linear parameters for fluid network
        """

        super(Fluid, self)._define_non_linear_parameters(b_arc, b_netw)

        b_arc.para_pressure_in = pyo.Param(
            domain=pyo.Reals, initialize=self.processed_coeff.time_independent["pressure_in"]
        )
        b_arc.var_lamba = pyo.Var(self.set_t, domain=pyo.NonNegativeReals)

        b_arc.var_Reynolds = pyo.Var(self.set_t, domain=pyo.NonNegativeReals)
        b_arc.var_pressure_out = pyo.Var(self.set_t, domain=pyo.NonNegativeReals, bounds=(1, b_arc.para_pressure_in))

        b_arc.para_epsilon = pyo.Param(initialize=0.00005)  # m
        # Use dynamic viscosity in Pa·s (e.g., hydrogen ~8.9e-6 Pa·s at 293 K)
        b_arc.para_mu = pyo.Param(initialize=8.9e-6)  # Pa·s
        b_arc.para_Temperature = pyo.Param(initialize=293)  # K
        b_arc.para_Rgas = pyo.Param(initialize=8314.5)  # J/(kmol·K) not used in Re
        b_arc.para_Zgas = pyo.Param(initialize=1)
        # Lower Heating Value to convert MW → kg/s (example: H2 ≈ 120 MJ/kg)
        b_arc.para_LHV = pyo.Param(initialize=120e6)  # J/kg
        # Numerical π for clarity
        b_arc.para_pi = pyo.Param(initialize=3.141592653589793)

        b_arc.var_diameter = pyo.Var(domain=pyo.NonNegativeReals, bounds=(0.13, 0.3), initialize=0.1)

        return b_arc

    def _define_non_linear_constraints(self, b_arc, b_netw):
        """
        Defines non-linear constraints for fluid network
        :param b_arc:
        :param b_netw:
        :return:
        """

        super(Fluid, self)._define_non_linear_constraints(b_arc, b_netw)

        def init_Reynolds(const, t):
            # var_flow in MW → W: *1e6; mass flow m_dot = P/LHV (kg/s)
            # Re = 4 * m_dot / (π * D * μ)
            return b_arc.var_Reynolds[t] == 4.0 * (b_arc.var_flow[t] * 1e6 / b_arc.para_LHV) / (
                    b_arc.para_pi * b_arc.var_diameter * b_arc.para_mu
            )

        b_arc.const_Reynolds = pyo.Constraint(self.set_t, rule=init_Reynolds)

        def init_lambda(const, t):
            return b_arc.var_lamba[t] == (
                    0.25 / (
                pyo.log10(
                    b_arc.para_epsilon / (3.7 * b_arc.var_diameter) +
                    5.74 / (b_arc.var_Reynolds[t] ** 0.9)
                )
            ) ** 2
            )

        b_arc.const_lambda = pyo.Constraint(self.set_t, rule=init_lambda)

        # Unit conversions and specific gas constant (H2: R ≈ 4124.19 J/(kg·K))
        b_arc.para_bar2Pa = pyo.Param(initialize=1e5)  # bar → Pa
        b_arc.para_Rspec = pyo.Param(initialize=4124.19)  # J/(kg·K)

        # --- inside Fluid._define_non_linear_constraints(self, b_arc, b_netw) ---
        def init_flow_pressure(const, t):
            # Convert to consistent SI units
            p_in_Pa = b_arc.para_pressure_in * b_arc.para_bar2Pa
            p_out_Pa = b_arc.var_pressure_out[t] * b_arc.para_bar2Pa
            # Convert energy flow (MW) to mass flow (kg/s): m_dot = P/LHV
            m_dot = (b_arc.var_flow[t] * 1e6) / b_arc.para_LHV

            # Steady-state isothermal compressible Darcy–Weisbach:
            # ϕ|ϕ| = (π^2 D^5 / (16 λ L Z R T)) * (p_in^2 - p_out^2)
            rhs = (
                    (b_arc.para_pi ** 2 * b_arc.var_diameter ** 5)
                    / (16.0 * b_arc.var_lamba[
                t] * b_arc.distance * b_arc.para_Zgas * b_arc.para_Rspec * b_arc.para_Temperature)
                    * (p_in_Pa ** 2 - p_out_Pa ** 2)
            )
            # Use m_dot * sqrt(m_dot^2) to represent ϕ|ϕ|
            return m_dot * (m_dot ** 2) ** 0.5 == rhs

        b_arc.const_flow_pressure = pyo.Constraint(self.set_t, rule=init_flow_pressure)


        return b_arc

    def _define_capex_constraints_arc(self, b_arc, b_netw, node_from, node_to):
        """
        Defines the capex of an arc and corresponding constraints for fluid network
        Uses diameter-based CAPEX formula: C_ij = (61e^(-2.74*D^0.5) + 376*(D^0.5)^2 + 2290*D^0.5 + 278)*L

        :param b_arc: pyomo arc block
        :param b_netw: pyomo network block
        :param str node_from: node from which arc comes
        :param str node_to: node to which arc goes
        :return: pyomo arc block
        """
        # Call parent method for basic setup but override the CAPEX calculation
        super()._define_capex_constraints_arc(b_arc, b_netw, node_from, node_to)

        def init_capex_diameter_based(const):
            # Diameter-based CAPEX formula: C_ij = (61*exp(-2.74*D^0.5) + 376*(D^0.5)^2 + 2290*D^0.5 + 278) * L
            D_sqrt = b_arc.var_diameter ** 0.5
            DELTA_P = 0
            for t in self.set_t:
                DELTA_P = DELTA_P + b_arc.para_pressure_in - b_arc.var_pressure_out[t]

            return (
                b_arc.var_capex_aux ==
                (61 * pyo.exp(-2.74 * D_sqrt) +
                 376 * (D_sqrt ** 2) +
                 2290 * D_sqrt +
                 278) * b_arc.distance
                + 1000000 * DELTA_P
            )



        # Override the CAPEX aux constraint with diameter-based formula
        if hasattr(b_arc, 'const_capex_aux'):
            b_arc.del_component(b_arc.const_capex_aux)

        if self.existing and self.decommission == "impossible":
            if hasattr(b_arc.var_diameter, 'value') and b_arc.var_diameter.value == 0:
                b_arc.const_capex_aux = pyo.Constraint(expr=b_arc.var_capex_aux == 0)
            else:
                b_arc.const_capex_aux = pyo.Constraint(rule=init_capex_diameter_based)
        else:
            # For new installations, always use diameter-based formula
            if hasattr(b_arc, 'big_m_transformation_required') and b_arc.big_m_transformation_required:
                # Remove existing disjunction if it exists
                if hasattr(b_arc, 'dis_installation'):
                    b_arc.del_component(b_arc.dis_installation)
                if hasattr(b_arc, 'disjunction_installation'):
                    b_arc.del_component(b_arc.disjunction_installation)

                b_arc.big_m_transformation_required = 1
                s_indicators = range(0, 2)

                def init_installation_diameter(dis, ind):
                    if ind == 0:  # network not installed
                        dis.const_capex_aux = pyo.Constraint(expr=b_arc.var_capex_aux == 0)
                        dis.const_not_installed = pyo.Constraint(expr=b_arc.var_diameter == 0)
                    else:  # network installed
                        dis.const_capex_aux = pyo.Constraint(rule=init_capex_diameter_based)

                b_arc.dis_installation = gdp.Disjunct(s_indicators, rule=init_installation_diameter)

                def bind_disjunctions_diameter(dis):
                    return [b_arc.dis_installation[i] for i in s_indicators]

                b_arc.disjunction_installation = gdp.Disjunction(rule=bind_disjunctions_diameter)
            else:
                b_arc.const_capex_aux = pyo.Constraint(rule=init_capex_diameter_based)

        # CAPEX and CAPEX aux relationship remains the same
        if hasattr(b_arc, 'const_capex'):
            b_arc.del_component(b_arc.const_capex)

        if self.existing:
            if not self.decommission == "impossible":
                b_arc.const_capex = pyo.Constraint(
                    expr=b_arc.var_capex
                    == (b_netw.para_size_initial[node_from, node_to] - b_arc.var_size)
                    * b_arc.para_decommissioning_cost_annual
                )
        else:
            b_arc.const_capex = pyo.Constraint(
                expr=b_arc.var_capex == b_arc.var_capex_aux
            )

        return b_arc


    def _calculate_energy_consumption(self):
        """
        Fits the performance parameters for a fluid network, i.e. the consumption at each node.
        """
        # Get energy consumption at nodes form file
        energycons = self.performance_data["energyconsumption"]

        for car in energycons:
            self.energy_consumption[car] = {}
            if energycons[car]["cons_model"] == 1:
                self.energy_consumption[car]["send"] = {}
                self.energy_consumption[car]["send"] = energycons[car]
                self.energy_consumption[car]["send"].pop("cons_model")
                self.energy_consumption[car]["receive"] = {}
                self.energy_consumption[car]["receive"]["k_flow"] = 0
                self.energy_consumption[car]["receive"]["k_flowDistance"] = 0
            elif energycons[car]["cons_model"] == 2:
                temp = energycons[car]
                self.energy_consumption[car]["send"] = {}
                self.energy_consumption[car]["send"]["k_flow"] = round(
                    temp["c"]
                    * temp["T"]
                    / temp["eta"]
                    / temp["LHV"]
                    * ((temp["p"] / 30) ** ((temp["gam"] - 1) / temp["gam"]) - 1),
                    4,
                )
                self.energy_consumption[car]["send"]["k_flowDistance"] = 0
                self.energy_consumption[car]["receive"] = {}
                self.energy_consumption[car]["receive"]["k_flow"] = 0
                self.energy_consumption[car]["receive"]["k_flowDistance"] = 0

    def _define_energyconsumption_arc(self, b_arc, b_netw):
        """
        Defines the energy consumption for an arc

        :param b_arc: pyomo arc block
        :param b_netw: pyomo network block
        :return: pyomo arc block
        """
        super(Fluid, self)._define_energyconsumption_arc(b_arc, b_netw)

        coeff_ti = self.processed_coeff.time_independent
        rated_capacity = coeff_ti["rated_capacity"]

        b_arc.var_consumption_send = pyo.Var(
            self.set_t,
            b_netw.set_consumed_carriers,
            domain=pyo.NonNegativeReals,
            bounds=(
                0,
                b_arc.para_size_max * rated_capacity,
            ),
        )
        b_arc.var_consumption_receive = pyo.Var(
            self.set_t,
            b_netw.set_consumed_carriers,
            domain=pyo.NonNegativeReals,
            bounds=(
                0,
                b_arc.para_size_max * rated_capacity,
            ),
        )

        # Sending node
        def init_consumption_send(const, t, car):
            return (
                b_arc.var_consumption_send[t, car]
                == b_arc.var_flow[t] * b_netw.para_send_kflow[car]
                + b_arc.var_flow[t]
                * b_netw.para_send_kflowDistance[car]
                * b_arc.distance
            )

        b_arc.const_consumption_send = pyo.Constraint(
            self.set_t, b_netw.set_consumed_carriers, rule=init_consumption_send
        )

        # Receiving node
        def init_consumption_receive(const, t, car):
            return (
                b_arc.var_consumption_receive[t, car]
                == b_arc.var_flow[t] * b_netw.para_receive_kflow[car]
                + b_arc.var_flow[t]
                * b_netw.para_receive_kflowDistance[car]
                * b_arc.distance
            )

        b_arc.const_consumption_receive = pyo.Constraint(
            self.set_t, b_netw.set_consumed_carriers, rule=init_consumption_receive
        )

        return b_arc

    def _define_emissions_arc(self, b_arc, b_netw):
        """
        Defines emission per arc for fluid network

        :param b_arc: pyomo arc block
        :param b_netw: pyomo network block
        :return: pyomo arc block
        """
        super(Fluid, self)._define_emissions_arc(b_arc, b_netw)

        coeff_ti = self.processed_coeff.time_independent

        b_arc.var_emissions = pyo.Var(self.set_t)

        def init_arc_emissions(const, t):
            return (
                b_arc.var_emissions[t]
                == b_arc.var_flow[t] * coeff_ti["emissionfactor"]
                + b_arc.var_losses[t] * coeff_ti["loss2emissions"]
            )

        b_arc.const_arc_emissions = pyo.Constraint(self.set_t, rule=init_arc_emissions)

        return b_arc

    def _define_emission_constraints(self, b_netw):
        """
        Defines emissions from fluid network

        :param b_netw: pyomo network block
        :return: pyomo network block
        """
        super(Fluid, self)._define_emission_constraints(b_netw)

        def init_netw_emissions(const, t, node):
            return b_netw.var_netw_emissions_pos[t, node] == sum(
                b_netw.arc_block[from_node, node].var_emissions[t]
                for from_node in b_netw.set_receives_from[node]
            )

        b_netw.const_netw_emissions = pyo.Constraint(
            self.set_t, self.set_nodes, rule=init_netw_emissions
        )
        return b_netw

    def _define_energyconsumption_total(self, b_netw):
        """
        Defines network consumption at each node for fluid network

        :param b_netw: pyomo network block
        :return: pyomo network block
        """
        super(Fluid, self)._define_energyconsumption_total(b_netw)

        def init_network_consumption(const, t, car, node):
            return b_netw.var_consumption[t, car, node] == sum(
                b_netw.arc_block[node, to_node].var_consumption_send[t, car]
                for to_node in b_netw.set_sends_to[node]
            ) + sum(
                b_netw.arc_block[from_node, node].var_consumption_receive[t, car]
                for from_node in b_netw.set_receives_from[node]
            )

        b_netw.const_netw_consumption = pyo.Constraint(
            self.set_t,
            b_netw.set_consumed_carriers,
            self.set_nodes,
            rule=init_network_consumption,
        )

        return b_netw

    def write_results_netw_design(self, h5_group, model_block, config, data):
        super(Fluid, self).write_results_netw_design(
            h5_group, model_block, config, data
        )

        coeff_ti = self.processed_coeff.time_independent

        for arc_name in model_block.set_arcs:
            arc = model_block.arc_block[arc_name]
            str = "".join(arc_name)
            arc_group = h5_group[str]

            total_emissions = (
                sum(arc.var_flow[t].value for t in self.set_t)
                * coeff_ti["emissionfactor"]
                + sum(arc.var_losses[t].value for t in self.set_t)
                * coeff_ti["loss2emissions"]
            )
            arc_group.create_dataset("total_emissions", data=total_emissions)

    def write_results_netw_operation(self, h5_group, model_block):
        super(Fluid, self).write_results_netw_operation(h5_group, model_block)

        for arc_name in model_block.set_arcs:
            arc = model_block.arc_block[arc_name]
            str = "".join(arc_name)
            arc_group = h5_group[str]

            for car in model_block.set_consumed_carriers:

                arc_group.create_dataset(
                    "consumption_send" + car,
                    data=[arc.var_consumption_send[t, car].value for t in self.set_t],
                )
                arc_group.create_dataset(
                    "consumption_receive" + car,
                    data=[
                        arc.var_consumption_receive[t, car].value for t in self.set_t
                    ],
                )
