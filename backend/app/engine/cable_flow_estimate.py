"""Cable loss and loading for a pattern of power put into and drawn from the network (D3, D10)."""

import numpy as np

from backend.app.engine.cable_flow_reading import CableFlowReading


class CableFlowEstimate:
	"""A quick one-pass estimate at the bus voltage; the full solver confirms the result later (D9)."""

	def __init__(self, topology, bus_voltage_volts, step_hours):
		# currents are worked out as power over the bus voltage, which ignores the small voltage sag
		self._topology = topology
		self._bus_voltage = bus_voltage_volts
		self._step_hours = step_hours
		self._loop_resistance = topology.segments.loop_resistance_ohms()

		return

	def of(self, injected_watt_hours, drawn_watt_hours):
		# both are bus-side energy per house for the hour; returns a CableFlowReading
		net_watts = (injected_watt_hours - drawn_watt_hours) / self._step_hours
		node_power = np.zeros(self._topology.node_count)
		node_power[: net_watts.size] = net_watts
		currents = self._topology.segment_flows(node_power) / self._bus_voltage
		loss_watt_hours = (
			float((np.square(currents) * self._loop_resistance).sum()) * self._step_hours
		)
		loading = self._topology.segments.loading_fraction(currents).max()
		swing = np.abs(self._topology.cumulative_from_root(currents * self._loop_resistance)).max()

		return CableFlowReading(loss_watt_hours, loading, swing / self._bus_voltage)
