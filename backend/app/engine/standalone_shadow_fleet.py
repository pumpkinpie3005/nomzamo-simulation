"""The same houses run alone, hour by hour beside the real run, as the yardstick for trading (D6, D7)."""

import numpy as np

from backend.app.engine.hourly_dispatch_engine import HourlyDispatchEngine


class StandaloneShadowFleet:
	"""Holds its own copy of every battery, so what a house would have with no network is always known."""

	def __init__(self, pv_fleet, battery_fleet):
		# the battery is copied, so stepping the shadow never moves the real battery
		self._pv_fleet = pv_fleet
		self._battery_fleet = battery_fleet.copy()
		self._unmet_watt_hours = np.zeros(battery_fleet.count)
		self._served_watt_hours = np.zeros(battery_fleet.count)

		return

	def step(self, demand_watt_hours, solar_factors):
		# one hour with no network, using the same dispatch rules as the real engine (C7)
		values = HourlyDispatchEngine.dispatch_one_hour(
			self._pv_fleet, self._battery_fleet, demand_watt_hours, solar_factors
		)
		self._unmet_watt_hours += values["unmet_demand_watt_hours"]
		self._served_watt_hours += values["demand_served_watt_hours"]

		return values

	@property
	def stored_watt_hours(self):
		# what each battery would hold now if the house had never traded

		return self._battery_fleet.stored_watt_hours

	@property
	def unmet_watt_hours(self):
		# demand each house would have left unmet so far, with no network

		return self._unmet_watt_hours.copy()

	@property
	def served_watt_hours(self):
		# demand each house would have served so far, with no network

		return self._served_watt_hours.copy()
