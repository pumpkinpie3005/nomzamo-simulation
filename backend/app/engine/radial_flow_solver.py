"""Solves the voltages and currents of a DC tree network for every hour at once (D3, D9)."""

import numpy as np

from backend.app import defaults
from backend.app.engine.radial_flow_result import RadialFlowResult


class RadialFlowSolver:
	"""The forward-backward sweep: currents added up the tree, then voltages walked down it."""

	def __init__(
		self,
		topology,
		bus_voltage_volts,
		tolerance_volts=defaults.FLOW_TOLERANCE_VOLTS,
		max_iterations=defaults.FLOW_MAX_ITERATIONS,
		collapse_fraction=defaults.FLOW_COLLAPSE_VOLTAGE_FRACTION,
	):
		# the root holds the bus voltage; every other node is a constant-power house or junction
		if bus_voltage_volts <= 0:
			raise ValueError("The bus voltage must be above 0 V.")

		self._topology = topology
		self._bus_voltage = bus_voltage_volts
		self._tolerance = tolerance_volts
		self._max_iterations = max_iterations
		self._collapse_voltage = collapse_fraction * bus_voltage_volts
		self._loop_resistance = topology.segments.loop_resistance_ohms()

		return

	def solve(self, node_power_watts):
		# power is (hours, nodes) with injection positive and draw negative; the root's own entry is
		# ignored because the root is the reference node whose power balances the network
		power = self._checked_power(node_power_watts)
		voltages, collapsed, settled = self._sweep_until_settled(power)
		node_currents = power / voltages
		segment_currents = self._topology.segment_flows(node_currents)
		losses = np.square(segment_currents) * self._loop_resistance
		arriving = self._topology.subtree_sums(node_currents)[..., self._topology.root]

		return RadialFlowResult(
			voltages, segment_currents, losses, -self._bus_voltage * arriving, settled & ~collapsed
		)

	def _checked_power(self, node_power_watts):
		# one column per node, and the root column set to zero on a copy
		power = np.atleast_2d(np.array(node_power_watts, dtype=float))
		if power.shape[-1] != self._topology.node_count:
			raise ValueError(
				f"Power is given for {power.shape[-1]} nodes but the network has {self._topology.node_count}."
			)

		if not np.isfinite(power).all():
			raise ValueError("Power values must be finite numbers.")

		power[..., self._topology.root] = 0.0

		return power

	def _sweep_until_settled(self, power):
		# repeated sweeps until no node in any hour moves by more than the tolerance
		voltages = np.full(power.shape, self._bus_voltage)
		collapsed = np.zeros(power.shape[0], dtype=bool)
		settled = np.zeros(power.shape[0], dtype=bool)
		for _ in range(self._max_iterations):
			voltages, moved, collapsed = self._one_sweep(power, voltages)
			settled = moved < self._tolerance
			if settled.all():
				break

		return voltages, collapsed, settled

	def _one_sweep(self, power, voltages):
		# currents from the latest voltages, summed up the tree, then the voltage at each node from the root
		currents = self._topology.segment_flows(power / voltages)
		drops = self._topology.cumulative_from_root(currents * self._loop_resistance)
		raw = self._bus_voltage + drops
		collapsed = raw.min(axis=-1) <= self._collapse_voltage
		new_voltages = np.maximum(raw, self._collapse_voltage)  # stops a divide by zero next sweep
		moved = np.abs(new_voltages - voltages).max(axis=-1)

		return new_voltages, moved, collapsed
