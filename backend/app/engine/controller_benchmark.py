"""Compares the simple selling rules with the ideal controller on a small cluster (T21)."""

import numpy as np

from backend.app import defaults
from backend.app.engine.benchmark_gap import BenchmarkGap
from backend.app.engine.ideal_controller_program import IdealControllerProgram


class ControllerBenchmark:
	"""Runs the rule-based study and the ideal programme on the same inputs. The ideal ignores cable limits."""

	def __init__(
		self, study, pv_fleet, battery_fleet, converters, max_houses=defaults.BENCHMARK_MAX_HOUSES
	):
		# the study holds the rules; the other equipment is what the ideal programme needs to play by the same battery rules
		self._study = study
		self._pv_fleet = pv_fleet
		self._battery_fleet = battery_fleet
		self._converters = converters
		self._max_houses = max_houses

		return

	def gap(self, demand_watt_hours, solar_factors, wallet_balances_rand, nobody_worse_off=True):
		# with nobody_worse_off, the ideal plan may not leave any house with more unmet demand than standing alone
		demand = np.asarray(demand_watt_hours, dtype=float)
		solar = np.asarray(solar_factors, dtype=float)
		if demand.ndim != 2 or demand.shape[1] > self._max_houses:
			raise ValueError(
				f"The benchmark is for small clusters of at most {self._max_houses} houses."
			)

		rules = self._study.run(demand, solar, wallet_balances_rand)
		caps = rules.standalone_unmet_watt_hours if nobody_worse_off else None
		ideal = self._ideal_program(demand, solar).solve(caps)

		return BenchmarkGap(rules.standalone_unmet_watt_hours, rules.unmet_watt_hours, ideal)

	def _ideal_program(self, demand, solar):
		# the same panels, batteries and converters, with every transfer passing through two converters
		step = self._battery_fleet.step_hours
		pv_watt_hours = self._pv_fleet.output_for(solar) * step
		efficiency = float(np.mean(self._converters.efficiency)) ** 2
		rated_watt_hours = self._converters.rated_watts * step

		return IdealControllerProgram(
			self._battery_fleet.operating_limits(),
			pv_watt_hours,
			demand,
			rated_watt_hours,
			efficiency,
		)
