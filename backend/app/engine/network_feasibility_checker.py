"""Checks a network against the laws of circuits and the engineering limits, in plain English (D9)."""

import numpy as np

from backend.app.engine.compliance_reminders import ComplianceReminders
from backend.app.engine.feasibility_report import FeasibilityReport
from backend.app.engine.radial_flow_solver import RadialFlowSolver


class NetworkFeasibilityChecker:
	"""Solves the flows for the hours given, then tests every limit. It never changes the network."""

	def __init__(self, topology, bus_voltage_volts, converters, limits, solver=None):
		# the solver can be swapped in tests; by default it holds the root at the bus voltage
		self._topology = topology
		self._bus_voltage = bus_voltage_volts
		self._converters = converters
		self._limits = limits
		self._solver = solver or RadialFlowSolver(topology, bus_voltage_volts)

		return

	def check(self, node_power_watts):
		# power is (hours, nodes), injection positive; the first nodes are the houses
		power = np.atleast_2d(np.asarray(node_power_watts, dtype=float))
		report = FeasibilityReport(ComplianceReminders.all())
		self._check_bus_voltage(report)
		result = self._solver.solve(power)
		self._check_convergence(report, result)
		usable = result.converged
		if usable.any():
			self._check_cable_current(report, result, usable)
			self._check_voltage_band(report, result, usable)
			self._check_cable_loss(report, result, power, usable)
		self._check_converters(report, power[:, : self._topology.house_count])

		return report

	def _check_bus_voltage(self, report):
		# above extra-low voltage, stricter safety rules apply that this tool does not model
		if not self._limits.bus_voltage_is_extra_low(self._bus_voltage):
			report.add(
				"bus voltage",
				f"The bus voltage of {self._bus_voltage:g} V is above the extra-low-voltage limit of "
				f"{self._limits.max_extra_low_voltage_volts:g} V, so stricter safety rules apply.",
			)

		return

	def _check_convergence(self, report, result):
		# a network that cannot deliver the power asked of it has no valid voltages at all
		failed = int((~result.converged).sum())
		if failed:
			report.add(
				"power delivery",
				f"In {failed} hour(s) the cables cannot deliver the power asked of them: "
				"the voltage collapses. Use thicker cable, a higher bus voltage or shorter runs.",
			)

		return

	def _check_cable_current(self, report, result, usable):
		# each cable has a safe current; the worst hour decides
		segments = self._topology.segments
		loading = segments.loading_fraction(result.segment_currents[usable])
		over = loading > 1.0
		if over.any():
			worst = int(np.argmax(loading.max(axis=0)))
			report.add(
				"cable current",
				f"{int(over.any(axis=0).sum())} cable segment(s) carry more than their safe current in "
				f"{int(over.any(axis=1).sum())} hour(s). Worst: the {segments.lengths_metres()[worst]:.0f} m "
				f"cable to node {int(self._topology.child_node_of_segment()[worst])} reaches "
				f"{loading[:, worst].max() * 100:.0f}% of its limit.",
			)

		return

	def _check_voltage_band(self, report, result, usable):
		# a house sees sag when others draw and a rise when others sell, so both ends are tested
		deviation = np.abs(result.node_voltages[usable] - self._bus_voltage) / self._bus_voltage
		over = deviation > self._limits.max_deviation_fraction
		if over.any():
			worst = int(np.argmax(deviation.max(axis=0)))
			report.add(
				"voltage band",
				f"{int(over.any(axis=0).sum())} node(s) stray more than "
				f"{self._limits.max_deviation_fraction * 100:g}% from the bus voltage in "
				f"{int(over.any(axis=1).sum())} hour(s). Worst: node {worst} is "
				f"{deviation[:, worst].max() * 100:.1f}% off.",
			)

		return

	def _check_cable_loss(self, report, result, power, usable):
		# heat in the cables wastes solar energy, so the loss is held to a share of the energy fed in
		limit = self._limits.max_loss_fraction
		if limit is None:
			return

		houses = power[usable, : self._topology.house_count]
		fed_in = (
			np.maximum(houses, 0.0).sum()
			+ np.maximum(result.root_injection_watts()[usable], 0.0).sum()
		)
		lost = result.segment_losses_watts[usable].sum()
		if fed_in > 0 and lost / fed_in > limit:
			report.add(
				"cable loss",
				f"The cables lose {lost / fed_in * 100:.1f}% of the energy fed in, "
				f"and the limit is {limit * 100:g}%. Use thicker cable or shorter runs.",
			)

		return

	def _check_converters(self, report, house_power):
		# each house's converter has a rating, and the solver does not know about it
		over = self._converters.exceeds_rating(house_power)
		if over.any():
			report.add(
				"converter rating",
				f"{int(over.any(axis=0).sum())} house(s) send or draw more power than their converter "
				f"is rated for, in {int(over.any(axis=1).sum())} hour(s).",
			)

		return
