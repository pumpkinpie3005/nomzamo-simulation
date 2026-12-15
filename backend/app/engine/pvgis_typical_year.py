"""A typical year of hourly solar factors built from PVGIS hourly data (assumption C10)."""

import json

import numpy as np
import pandas as pd

from backend.app import defaults

WATTS_PER_KILOWATT = 1000.0  # CONVENTION: PVGIS power is in watts for a panel rated in kW


class PvgisTypicalYear:
	"""Averages every available year into one table keyed by month, day and UTC hour."""

	def __init__(self, factor_by_month_day_hour):
		# the table is a Series indexed by (month, day, hour) holding output per watt of panel
		if factor_by_month_day_hour.empty:
			raise ValueError("The PVGIS data has no hourly values.")

		self._table = factor_by_month_day_hour

		return

	@classmethod
	def from_json_text(cls, text, peak_power_kilowatts=defaults.PVGIS_PEAK_POWER_KILOWATTS):
		# PVGIS JSON: outputs.hourly is a list of {"time": "YYYYMMDD:HHMM" (UTC), "P": watts, ...}
		try:
			hourly = json.loads(text)["outputs"]["hourly"]
		except (ValueError, KeyError, TypeError) as problem:
			raise ValueError("The solar data file is not PVGIS hourly JSON.") from problem

		times = pd.to_datetime([row["time"] for row in hourly], format="%Y%m%d:%H%M")
		watts = np.array([row["P"] for row in hourly], dtype=float)
		factors = pd.Series(watts / (peak_power_kilowatts * WATTS_PER_KILOWATT), index=times)

		return cls(cls._average_over_years(factors))

	@staticmethod
	def _average_over_years(factors):
		# the same calendar hour in every year is averaged, so one odd cloudy year counts for little
		keys = [factors.index.month, factors.index.day, factors.index.hour]

		return factors.groupby(keys).mean()

	def factors_for(self, time_axis):
		# (hours,) one value per hour of the run; Feb 29 borrows Feb 28 when the data has no Feb 29
		utc_times = time_axis.timestamps.tz_convert("UTC")
		wanted = pd.MultiIndex.from_arrays(
			[utc_times.month, self._lookup_day(utc_times), utc_times.hour]
		)
		values = self._table.reindex(wanted).to_numpy()
		if np.isnan(values).any():
			raise ValueError("The PVGIS data does not cover every hour of the run.")

		return values

	def _lookup_day(self, utc_times):
		# a leap day is missing from the table when none of the downloaded years had one
		day = np.asarray(utc_times.day)
		leap_day = (np.asarray(utc_times.month) == 2) & (day == 29)
		months = self._table.index.get_level_values(0)
		days = self._table.index.get_level_values(1)
		table_has_leap_day = bool(((months == 2) & (days == 29)).any())

		return np.where(leap_day & (not table_has_leap_day), 28, day)
