"""Layout 1: one row per hour, one column per house, with a timestamp column."""

import numpy as np

from backend.app import defaults
from backend.app.engine.demand_file_error import DemandFileError
from backend.app.engine.demand_layout import DemandLayout


class WideDemandLayout(DemandLayout):
	"""Timestamp, then one column of energy for each house."""

	def matches(self, column_names):
		# a timestamp column plus anything else

		return self.column_called(column_names, defaults.UPLOAD_TIMESTAMP_COLUMN_NAMES) is not None

	def to_wide(self, frame):
		# the house columns keep the order they have in the file
		timestamp_column = self.column_called(frame.columns, defaults.UPLOAD_TIMESTAMP_COLUMN_NAMES)
		house_columns = [column for column in frame.columns if column != timestamp_column]
		if not house_columns:
			raise DemandFileError(
				["The file needs at least one house column next to the timestamp."]
			)

		times = self.timestamps_from(frame[timestamp_column])
		self.refuse_repeated_times(times)
		row_numbers = np.arange(len(frame)) + 2  # row 1 is the header
		numbers = self.numbers_from(frame[house_columns].reset_index(drop=True), row_numbers)
		numbers.index = times

		return numbers.sort_index()
