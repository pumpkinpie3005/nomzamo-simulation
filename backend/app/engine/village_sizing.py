"""The panel and battery chosen for every house of a village, and what they cost."""

import numpy as np

from backend.app.engine.battery_fleet import BatteryFleet
from backend.app.engine.pv_fleet import PvFleet


class VillageSizing:
	"""One number per house for each size. Houses of one cohort share numbers only in cohort mode."""

	def __init__(self, panel_watts, battery_watt_hours, annual_cost_rand):
		# all three are arrays with one entry per house
		self._panel_watts = np.array(panel_watts, dtype=float)
		self._battery_watt_hours = np.array(battery_watt_hours, dtype=float)
		self._annual_cost_rand = np.array(annual_cost_rand, dtype=float)

		return

	@property
	def panel_watts(self):
		# peak watts of panel for each house

		return self._panel_watts.copy()

	@property
	def battery_watt_hours(self):
		# watt-hours of battery for each house

		return self._battery_watt_hours.copy()

	@property
	def annual_cost_rand(self):
		# yearly cost of each house's equipment

		return self._annual_cost_rand.copy()

	def total_annual_cost_rand(self):
		# the yearly cost of upgrading the whole village

		return float(self._annual_cost_rand.sum())

	def pv_fleet(self):
		# the panels, ready for the simulator

		return PvFleet(self._panel_watts)

	def battery_fleet(self, **battery_rules):
		# the batteries, ready for the simulator; rules such as efficiencies can be overridden

		return BatteryFleet(self._battery_watt_hours, **battery_rules)
