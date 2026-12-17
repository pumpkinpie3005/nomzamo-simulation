"""The first half of a networked hour: each house serves its own load before anything is traded (C7)."""

import numpy as np


class OwnLoadStage:
	"""Solar serves the load, then the battery, and what is left is spare solar or unmet demand."""

	def __init__(self, pv_fleet, battery_fleet, demand_watt_hours, solar_factors):
		# the battery is moved by this stage: it discharges to serve the load, but is not charged yet
		self.pv_watt_hours = pv_fleet.output_for(solar_factors) * battery_fleet.step_hours
		self.demand_watt_hours = np.asarray(demand_watt_hours, dtype=float)
		self.direct_use_watt_hours = np.minimum(self.pv_watt_hours, self.demand_watt_hours)
		still_wanted = self.demand_watt_hours - self.direct_use_watt_hours
		self.battery_discharge_watt_hours = battery_fleet.discharge(still_wanted)
		self.unmet_watt_hours = still_wanted - self.battery_discharge_watt_hours
		self.spare_solar_watt_hours = self.pv_watt_hours - self.direct_use_watt_hours

		return

	@property
	def served_watt_hours(self):
		# demand met from the house's own sun and battery

		return self.direct_use_watt_hours + self.battery_discharge_watt_hours
