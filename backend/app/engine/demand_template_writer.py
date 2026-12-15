"""Writes a blank demand workbook for engineers to fill in (assumption B5)."""

from pathlib import Path

import pandas as pd

from backend.app import defaults
from backend.app.engine.demand_file_error import DemandFileError
from backend.app.engine.demand_file_reader import DEMAND_SHEET_NAME

READ_ME_SHEET_NAME = (
	"Read me"  # CONVENTION: second sheet, so the reader finds the Demand sheet by name
)
TIMESTAMP_FORMAT = "%Y-%m-%d %H:%M"  # CONVENTION: the form the reader parses without guessing
TIMESTAMP_HEADER = "Timestamp"  # CONVENTION: one of the accepted timestamp headers


class DemandTemplateWriter:
	"""Gives one row per hour of the run and one empty column per house."""

	def write(self, path, house_labels, time_axis):
		# the hours come from the run itself, so the template always matches the study
		path = Path(path)
		if not house_labels:
			raise DemandFileError(["The template needs at least one house."])

		frame = self._blank_table(house_labels, time_axis)
		suffix = path.suffix.lower()
		if suffix == ".csv":
			frame.to_csv(path, index=False)
		elif suffix == ".xlsx":
			self._write_workbook(path, frame)
		else:
			raise DemandFileError(
				[f"The template must be saved as a csv or xlsx file, not {path.name}."]
			)

		return path

	@staticmethod
	def _blank_table(house_labels, time_axis):
		# local clock times, written as text so no program can quietly change their format
		times = time_axis.timestamps.tz_localize(None).strftime(TIMESTAMP_FORMAT)
		frame = pd.DataFrame({TIMESTAMP_HEADER: times})
		for label in house_labels:
			frame[str(label)] = ""

		return frame

	def _write_workbook(self, path, frame):
		# the data sheet first, the instructions second
		with pd.ExcelWriter(path) as writer:
			frame.to_excel(writer, sheet_name=DEMAND_SHEET_NAME, index=False)
			pd.DataFrame({READ_ME_SHEET_NAME: self._instructions()}).to_excel(
				writer, sheet_name=READ_ME_SHEET_NAME, index=False
			)

		return

	@staticmethod
	def _instructions():
		# plain sentences, because the people filling this in are not programmers
		return [
			f"Fill in the {DEMAND_SHEET_NAME} sheet: one row for each hour, one column for each house.",
			"Each number is the energy the house used in that hour, in watt-hours (Wh).",
			"If your numbers are in kilowatt-hours (kWh), choose kWh when you upload the file.",
			"Times are local clock times in the village. Do not change the Timestamp column.",
			"Every cell needs a number. Use 0 when the house used nothing.",
			"Readings every 15 or 30 minutes are fine: they are added up into hours.",
			f"One house cannot use more than {defaults.MAX_PLAUSIBLE_HOURLY_WATT_HOURS:g} Wh in an hour.",
			"You can also upload a file with three columns: house_id, timestamp and watt_hours.",
		]
