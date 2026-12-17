"""What a dispatch run produced, and the energy balance it must satisfy."""

import numpy as np

# amounts of energy in each hour; these add up over time
FLOW_SERIES = (
	"pv_generation_watt_hours",
	"demand_watt_hours",
	"demand_served_watt_hours",
	"unmet_demand_watt_hours",
	"charge_watt_hours",
	"discharge_watt_hours",
	"curtailment_watt_hours",
	"energy_sold_watt_hours",
	"energy_bought_watt_hours",
)
# conditions at the end of each hour; these do not add up
STATE_SERIES = ("state_of_charge_fraction", "stored_watt_hours")
# series that make sense when every house is added up (a fraction does not)
VILLAGE_SERIES = FLOW_SERIES + ("stored_watt_hours",)


class DispatchResult:
	"""Records every series hour by hour for chosen houses, and totals for all houses.

	Keeping hour by hour detail only for a sample keeps memory small for large villages.
	"""

	def __init__(self, hour_count, house_count, recorded_house_indices=None):
		# default is to record everyone, which suits small cases and tests
		if recorded_house_indices is None:
			recorded_house_indices = range(house_count)
		recorded = np.array(list(recorded_house_indices), dtype=int)

		if recorded.size and (recorded.min() < 0 or recorded.max() >= house_count):
			raise ValueError("A recorded house is outside the fleet.")

		self.recorded_house_indices = recorded
		self._hourly = {
			name: np.zeros((hour_count, recorded.size)) for name in FLOW_SERIES + STATE_SERIES
		}
		self._totals = {name: np.zeros(house_count) for name in FLOW_SERIES}
		# the whole village, every house added up, for each hour; costs one sum per series per hour
		self._village = {name: np.zeros(hour_count) for name in VILLAGE_SERIES}

		return

	def record_hour(self, hour_index, values):
		# values maps each series name to one number per house for this hour
		for name, per_house in values.items():
			self._hourly[name][hour_index] = per_house[self.recorded_house_indices]

			if name in self._village:
				self._village[name][hour_index] = per_house.sum()

			if name in self._totals:
				self._totals[name] += per_house

		return

	def hourly(self, series_name):
		# read-only (hours, recorded houses) array, so callers cannot change the record
		if series_name not in self._hourly:
			raise ValueError(f"Unknown series: {series_name}.")
		view = self._hourly[series_name].view()
		view.flags.writeable = False

		return view

	def village_hourly(self, series_name):
		# read-only (hours,) array of this series added up over every house, recorded or not
		if series_name not in self._village:
			raise ValueError(f"{series_name} has no village total (a fraction cannot be added up).")
		view = self._village[series_name].view()
		view.flags.writeable = False

		return view

	def total_watt_hours(self, series_name):
		# one total per house over the whole run
		if series_name not in self._totals:
			raise ValueError(f"{series_name} is not a flow, so it has no total.")

		return self._totals[series_name].copy()

	@staticmethod
	def _balance_errors(values):
		# supply side: sun, battery output and energy bought go to the load, the battery, the bin or a buyer
		# (bought energy is part of demand served; with no trading, sold and bought are simply absent)
		bought = values.get("energy_bought_watt_hours", 0.0)
		sold = values.get("energy_sold_watt_hours", 0.0)
		supply_error = values["pv_generation_watt_hours"] + values["discharge_watt_hours"] + bought
		supply_error = (
			supply_error - values["demand_served_watt_hours"] - values["charge_watt_hours"]
		)
		supply_error = supply_error - values["curtailment_watt_hours"] - sold

		# demand side: all demand is either served or unmet
		demand_error = values["demand_watt_hours"] - values["demand_served_watt_hours"]
		demand_error = demand_error - values["unmet_demand_watt_hours"]

		return supply_error, demand_error

	def verify_hour(self, hour_index, values, tolerance_watt_hours):
		# stop the run at the first hour that does not balance, naming the house
		supply_error, demand_error = self._balance_errors(values)

		for side, error in (("supply", supply_error), ("demand", demand_error)):
			worst_house = int(np.abs(error).argmax())
			if abs(error[worst_house]) > tolerance_watt_hours:
				raise ValueError(
					f"Energy balance broken on the {side} side in hour {hour_index}, house {worst_house}: "
					f"off by {error[worst_house]:.6f} Wh."
				)

		return
