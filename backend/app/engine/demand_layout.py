"""The interface for one way of laying out a demand file. New layouts are new classes (B5)."""

from abc import ABC, abstractmethod

import pandas as pd

from backend.app.engine.demand_file_error import DemandFileError


class DemandLayout(ABC):
	"""Recognises its own header names and turns the file into a wide table of numbers."""

	@abstractmethod
	def matches(self, column_names):
		# true when the headers look like this layout

		raise NotImplementedError

	@abstractmethod
	def to_wide(self, frame):
		# a table with one row per timestamp, one column per house, numbers as given in the file

		raise NotImplementedError

	@staticmethod
	def normalised(name):
		# "House ID", "house_id" and " HOUSE_ID " are the same header

		return str(name).strip().lower().replace(" ", "_")

	def column_called(self, column_names, accepted_names):
		# the first real header whose normalised name is one of the accepted names, else None
		for name in column_names:
			if self.normalised(name) in accepted_names:
				return name

		return None

	@staticmethod
	def timestamps_from(texts):
		# every bad date is reported with its spreadsheet row (row 1 is the header)
		parsed = pd.to_datetime(pd.Series(texts).reset_index(drop=True), errors="coerce")
		bad_rows = parsed.index[parsed.isna()] + 2
		if len(bad_rows):
			raise DemandFileError(
				[
					f"Row {row} is not a date and time (for example 2025-03-01 07:00)."
					for row in bad_rows
				]
			)

		return pd.DatetimeIndex(parsed)

	@staticmethod
	def numbers_from(frame, row_labels):
		# blank or text cells are reported with their row and house, not silently turned into zero
		numbers = frame.apply(pd.to_numeric, errors="coerce")
		problems = []
		for house in frame.columns:
			bad = numbers[house].isna().to_numpy()
			problems += [f"Row {row} has no number for {house}." for row in row_labels[bad]]

		if problems:
			raise DemandFileError(problems)

		return numbers.astype(float)

	@staticmethod
	def refuse_repeated_times(index):
		# two rows for the same time would mean one of them is silently ignored
		repeated = index[index.duplicated()]
		if len(repeated):
			raise DemandFileError([f"The time {time} appears twice." for time in repeated.unique()])

		return
