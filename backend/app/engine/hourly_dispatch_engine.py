"""Hour by hour energy flow for every house at once, with no network between houses."""

import numpy as np

from backend.app import defaults
from backend.app.engine.dispatch_result import DispatchResult


class HourlyDispatchEngine:
	"""Runs solar and battery for independent houses. Loops over hours, never over houses."""

	def __init__(
		self,
		verify_each_hour=True,
		balance_tolerance_watt_hours=defaults.ENERGY_BALANCE_TOLERANCE_WATT_HOURS,
	):
		# checking every hour is cheap (a few array operations) and catches bugs at the source
		self.verify_each_hour = verify_each_hour
		self.balance_tolerance_watt_hours = balance_tolerance_watt_hours

		return

	def run(
		self, pv_fleet, battery_fleet, demand_watt_hours, solar_factors, recorded_house_indices=None
	):
		# the battery fleet is used up by the run: its charge ends where the run ends
		demand = np.asarray(demand_watt_hours, dtype=float)
		solar = np.asarray(solar_factors, dtype=float)
		self._check_inputs(pv_fleet, battery_fleet, demand, solar)

		result = DispatchResult(demand.shape[0], demand.shape[1], recorded_house_indices)
		for hour_index in range(demand.shape[0]):
			values = self.dispatch_one_hour(
				pv_fleet, battery_fleet, demand[hour_index], solar[hour_index]
			)
			if self.verify_each_hour:
				result.verify_hour(hour_index, values, self.balance_tolerance_watt_hours)
			result.record_hour(hour_index, values)

		return result

	@staticmethod
	def _check_inputs(pv_fleet, battery_fleet, demand, solar):
		# misaligned arrays would give plausible but wrong answers, so refuse them up front
		if demand.shape != solar.shape:
			raise ValueError("Demand and solar factors must have the same shape (hours, houses).")

		if (
			demand.ndim != 2
			or demand.shape[1] != pv_fleet.count
			or demand.shape[1] != battery_fleet.count
		):
			raise ValueError("Demand needs one column per house, matching both fleets.")

		if np.any(demand < 0):
			raise ValueError("Demand cannot be negative.")

		return

	@staticmethod
	def dispatch_one_hour(pv_fleet, battery_fleet, demand_watt_hours, solar_factors):
		# one hour for every house; the order of these steps is assumption C7: solar, then battery, then unmet; spare to battery, then waste
		pv_watt_hours = pv_fleet.output_for(solar_factors) * battery_fleet.step_hours

		direct_use = np.minimum(pv_watt_hours, demand_watt_hours)
		still_wanted = demand_watt_hours - direct_use
		from_battery = battery_fleet.discharge(still_wanted)

		spare_solar = pv_watt_hours - direct_use
		into_battery = battery_fleet.charge(spare_solar)

		return {
			"pv_generation_watt_hours": pv_watt_hours,
			"demand_watt_hours": demand_watt_hours,
			"demand_served_watt_hours": direct_use + from_battery,
			"unmet_demand_watt_hours": still_wanted - from_battery,
			"charge_watt_hours": into_battery,
			"discharge_watt_hours": from_battery,
			"curtailment_watt_hours": spare_solar - into_battery,
			"state_of_charge_fraction": battery_fleet.state_of_charge_fraction(),
			"stored_watt_hours": battery_fleet.stored_watt_hours,
		}
