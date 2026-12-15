"""Rules a wide demand table must pass before it can be used (assumption B5)."""

import pandas as pd

from backend.app import defaults

MINUTES_PER_HOUR = 60  # CONVENTION: the engine's step is one hour


class DemandTableChecker:
	"""Collects every problem in the table as plain sentences instead of stopping at the first."""

	def problems_in(self, table, unit):
		# no rows or houses means nothing else can be checked, so say so on its own
		if unit not in defaults.UPLOAD_UNIT_TO_WATT_HOURS:
			known = ", ".join(defaults.UPLOAD_UNIT_TO_WATT_HOURS)

			return [f"The unit '{unit}' is not known. Use one of: {known}."]

		if table.shape[0] == 0:
			return ["The file has no rows."]

		if table.shape[1] == 0:
			return ["The file has no houses."]

		return self._timing_problems(table.index) + self._value_problems(table, unit)

	def _timing_problems(self, index):
		# the rows must be evenly spaced, with a step that divides an hour, and cover whole hours
		step = self._step_minutes(index)
		if step is None:
			return []

		if step <= 0 or MINUTES_PER_HOUR % step != 0:
			return [f"The time between rows ({step:g} minutes) must fit evenly into an hour."]

		return self._gap_problems(index, step) + self._partial_hour_problems(index, step)

	@staticmethod
	def _step_minutes(index):
		# the smallest gap between rows is taken as the intended step; a single row has no step
		if len(index) < 2:
			return None

		return float(index.to_series().diff().dropna().min() / pd.Timedelta(minutes=1))

	@staticmethod
	def _gap_problems(index, step):
		# every row after the first must be exactly one step after the one before
		expected = pd.date_range(index[0], index[-1], freq=pd.Timedelta(minutes=step))
		missing = expected.difference(index)

		return [f"The row for {time:%Y-%m-%d %H:%M} is missing." for time in missing]

	@staticmethod
	def _partial_hour_problems(index, step):
		# an hour with only some of its rows would give a wrong energy total
		rows_per_hour = int(MINUTES_PER_HOUR / step)
		counts = pd.Series(1, index=index).groupby(index.floor("h")).sum()
		partial = counts[counts != rows_per_hour]

		return [
			f"The hour starting {time:%Y-%m-%d %H:%M} is an incomplete hour."
			for time in partial.index
		]

	@staticmethod
	def _value_problems(table, unit):
		# negative energy is impossible, and a huge hourly value usually means the wrong unit
		scale = defaults.UPLOAD_UNIT_TO_WATT_HOURS[unit]
		problems = []
		negative = table < 0
		for house in table.columns:
			for time in table.index[negative[house].to_numpy()]:
				problems.append(f"House {house} has a negative value at {time:%Y-%m-%d %H:%M}.")

		hourly = table.groupby(table.index.floor("h")).sum() * scale
		for house in hourly.columns:
			if hourly[house].max() > defaults.MAX_PLAUSIBLE_HOURLY_WATT_HOURS:
				problems.append(
					f"House {house} uses more than {defaults.MAX_PLAUSIBLE_HOURLY_WATT_HOURS:g} Wh "
					f"in an hour, which is more than a picogrid can supply. Please check the unit "
					f"(Wh or kWh)."
				)

		return problems
