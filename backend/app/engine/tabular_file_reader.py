"""Loads the cells of a csv or Excel file as they are written, for any kind of upload."""

from pathlib import Path

import pandas as pd

from backend.app.engine.file_problems_error import FileProblemsError


class TabularFileReader:
	"""Opens csv and xlsx files; the caller decides what the columns mean."""

	def __init__(self, error_class=FileProblemsError, preferred_sheet_name=None):
		# the error class lets each kind of upload raise its own kind of error;
		# an Excel file with a sheet of the preferred name is read from that sheet
		self._error_class = error_class
		self._preferred_sheet_name = preferred_sheet_name

		return

	def load(self, path):
		# every cell is read as it is written; the caller turns text into dates and numbers
		path = Path(path)
		if not path.is_file():
			raise self._error_class([f"The file {path.name} could not be found."])

		suffix = path.suffix.lower()
		if suffix == ".csv":
			frame = self._read_csv(path)
		elif suffix == ".xlsx":
			frame = self._read_excel(path)
		else:
			raise self._error_class([f"The file {path.name} must be a csv or xlsx file."])

		if frame.shape[1] == 0:
			raise self._error_class(["The file is empty."])

		return frame

	@staticmethod
	def _read_csv(path):
		# an empty file has nothing to parse, which pandas reports as an error
		try:
			return pd.read_csv(path, dtype=str, keep_default_na=False)
		except pd.errors.EmptyDataError:
			return pd.DataFrame()

	def _read_excel(self, path):
		# the preferred sheet when the file has one, otherwise the first sheet
		with pd.ExcelFile(path) as workbook:  # closed afterwards so the file is not left locked
			sheets = workbook.sheet_names
			sheet = (
				self._preferred_sheet_name if self._preferred_sheet_name in sheets else sheets[0]
			)

			return pd.read_excel(workbook, sheet_name=sheet, dtype=object)
