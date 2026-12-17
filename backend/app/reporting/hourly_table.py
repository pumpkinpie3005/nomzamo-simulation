"""One hourly table in kWh: demand, generation, net, battery, unmet and curtailed energy (F1)."""

import pandas as pd

from backend.app.engine import units

# column title -> the dispatch series it shows; titles say the unit because Excel has no other place for it
SERIES_COLUMNS = {
	"Demand (kWh)": "demand_watt_hours",
	"PV generation (kWh)": "pv_generation_watt_hours",
	"Stored in battery at end of hour (kWh)": "stored_watt_hours",
	"Battery charged (kWh)": "charge_watt_hours",
	"Battery discharged (kWh)": "discharge_watt_hours",
	"Unmet demand (kWh)": "unmet_demand_watt_hours",
	"Curtailed PV (kWh)": "curtailment_watt_hours",
}
NET_COLUMN = "Net: generation minus demand (kWh)"  # positive is an excess, negative is a deficit
TIME_COLUMNS = ("Date and hour", "Hour of day")


class HourlyTable:
	"""Turns a dispatch record into a table. It reads the record and never changes it."""

	def __init__(self, time_axis):
		# the time axis gives each row its local date and hour
		self._time_axis = time_axis

		return

	def for_house(self, dispatch, house_index):
		# the hours of one recorded house, found by its house number
		recorded = list(dispatch.recorded_house_indices)
		if house_index not in recorded:
			raise ValueError(f"House {house_index} was not recorded hour by hour.")
		column = recorded.index(house_index)
		series = {title: dispatch.hourly(name)[:, column] for title, name in SERIES_COLUMNS.items()}

		return self._table(series)

	def for_village(self, dispatch):
		# every house added up, whether or not the house was recorded hour by hour
		series = {title: dispatch.village_hourly(name) for title, name in SERIES_COLUMNS.items()}

		return self._table(series)

	def _table(self, series_in_watt_hours):
		# time columns first, then the energy columns in kWh, with the net worked out from them
		table = pd.DataFrame(
			{
				TIME_COLUMNS[0]: self._time_axis.timestamps.strftime("%Y-%m-%d %H:%M"),
				TIME_COLUMNS[1]: self._time_axis.hour_of_day,
			}
		)
		for title, watt_hours in series_in_watt_hours.items():
			table[title] = units.watt_hours_to_kilowatt_hours(watt_hours)
		table.insert(
			len(TIME_COLUMNS) + 2,
			NET_COLUMN,
			table["PV generation (kWh)"] - table["Demand (kWh)"],
		)

		return table
