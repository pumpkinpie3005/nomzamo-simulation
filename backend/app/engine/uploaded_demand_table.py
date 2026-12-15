"""Uploaded demand held as hourly watt-hours, ready to line up with a simulation run (B2, B5)."""

from backend.app import defaults
from backend.app.engine.demand_file_error import DemandFileError
from backend.app.engine.demand_table_checker import DemandTableChecker


class UploadedDemandTable:
	"""One value per hour per house, in Wh. Built only from a table that passed every check."""

	def __init__(self, hourly_watt_hours, house_labels):
		# kept private and copied out, so a caller cannot change measured data by accident
		self._hourly = hourly_watt_hours.astype(float)
		self.house_labels = tuple(house_labels)

		return

	@classmethod
	def from_wide(cls, table, unit=defaults.UPLOAD_DEFAULT_UNIT):
		# every problem is collected first, so the engineer fixes the file once
		problems = DemandTableChecker().problems_in(table, unit)
		if problems:
			raise DemandFileError(problems)

		scale = defaults.UPLOAD_UNIT_TO_WATT_HOURS[unit]
		hourly = (
			table.groupby(table.index.floor("h")).sum() * scale
		)  # energy adds up within an hour

		return cls(hourly, [str(name) for name in table.columns])

	@property
	def house_count(self):
		# number of houses in the file

		return len(self.house_labels)

	@property
	def values(self):
		# (hours, houses) in Wh; a copy

		return self._hourly.to_numpy().copy()

	def values_for(self, time_axis, hour_positions=None):
		# the file's clock times are the village's local times, so they are matched to the axis directly;
		# hour_positions picks some hours of the axis (a chunk of days) so big runs match a bit at a time
		local_hours = time_axis.timestamps.tz_localize(None)
		if hour_positions is not None:
			local_hours = local_hours[hour_positions]

		matched = self._hourly.reindex(local_hours)
		missing = matched.index[matched.isna().any(axis=1)]
		if len(missing):
			raise DemandFileError(
				[f"The file has no demand for {missing[0]:%Y-%m-%d %H:%M} (the run needs it)."]
			)

		return matched.to_numpy(copy=True)
