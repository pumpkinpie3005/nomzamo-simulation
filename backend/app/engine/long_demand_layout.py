"""Layout 2: one row per house and hour, with a house, a timestamp and an energy column."""

import numpy as np

from backend.app import defaults
from backend.app.engine.demand_file_error import DemandFileError
from backend.app.engine.demand_layout import DemandLayout


class LongDemandLayout(DemandLayout):
	"""House id, timestamp, energy: the shape most meter exports and databases give."""

	def matches(self, column_names):
		# all three headers must be present

		return None not in self._columns(column_names)

	def _columns(self, column_names):
		# the real header names for house, timestamp and energy, in that order
		return (
			self.column_called(column_names, defaults.UPLOAD_HOUSE_COLUMN_NAMES),
			self.column_called(column_names, defaults.UPLOAD_TIMESTAMP_COLUMN_NAMES),
			self.column_called(column_names, defaults.UPLOAD_ENERGY_COLUMN_NAMES),
		)

	def to_wide(self, frame):
		# houses appear in the order they are first seen, whatever order the rows are in
		house_column, time_column, energy_column = self._columns(frame.columns)
		times = self.timestamps_from(frame[time_column])
		row_numbers = np.arange(len(frame)) + 2  # row 1 is the header
		energy = self.numbers_from(frame[[energy_column]].reset_index(drop=True), row_numbers)
		houses = frame[house_column].astype(str).reset_index(drop=True)
		self._refuse_repeated_pairs(houses, times)

		wide = energy[energy_column].groupby([times, houses]).first().unstack(level=1)
		wide = wide[list(dict.fromkeys(houses))]  # keep first-seen house order
		self._refuse_gaps(wide)

		return wide.sort_index()

	@staticmethod
	def _refuse_repeated_pairs(houses, times):
		# a repeated house and time would be summed or dropped without telling anyone
		repeated = houses.groupby([times, houses]).size()
		repeated = repeated[repeated > 1]
		if len(repeated):
			raise DemandFileError(
				[f"House {house} at {time} appears twice." for time, house in repeated.index]
			)

		return

	@staticmethod
	def _refuse_gaps(wide):
		# every house needs a value at every time that any house has one
		problems = [
			f"House {house} has no value at {time}."
			for house in wide.columns
			for time in wide.index[wide[house].isna()]
		]
		if problems:
			raise DemandFileError(problems)

		return
