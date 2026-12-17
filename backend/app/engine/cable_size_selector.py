"""Finds the cheapest cable that keeps a network inside every limit (T25, D14)."""

import numpy as np

from backend.app.engine.cable_selection import CableSelection
from backend.app.engine.cable_trial import CableTrial
from backend.app.engine.network_feasibility_checker import NetworkFeasibilityChecker


class CableSizeSelector:
	"""Tries cables from cheapest to dearest, one cable everywhere, and stops at the first that passes."""

	def __init__(self, catalogue, bus_voltage_volts, converters, limits):
		# the limits carry the voltage band, the extra-low-voltage ceiling and the loss limit
		self._catalogue = catalogue
		self._bus_voltage = bus_voltage_volts
		self._converters = converters
		self._limits = limits

		return

	def select(self, topology, node_power_watts):
		# power is (hours, nodes); give the hours that matter, such as the worst sunny and the worst evening
		power = np.atleast_2d(np.asarray(node_power_watts, dtype=float))
		trials = []
		for index in self._catalogue.cheapest_first():
			trial = self._try(topology, power, self._catalogue.type_at(int(index)).name)
			trials.append(trial)
			if trial.passed():
				break

		return CableSelection(trials)

	def _try(self, topology, power, cable_name):
		# lay the cable everywhere and run every check on it
		laid = topology.with_uniform_cable(cable_name, self._catalogue)
		checker = NetworkFeasibilityChecker(laid, self._bus_voltage, self._converters, self._limits)

		return CableTrial(cable_name, laid.capital_cost_rand(), checker.check(power))
