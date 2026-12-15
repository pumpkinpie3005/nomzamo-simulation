"""Reads an uploaded csv or Excel demand file into an UploadedDemandTable (assumption B5)."""

from pathlib import Path

import pandas as pd

from backend.app import defaults
from backend.app.engine.demand_file_error import DemandFileError
from backend.app.engine.long_demand_layout import LongDemandLayout
from backend.app.engine.uploaded_demand_table import UploadedDemandTable
from backend.app.engine.wide_demand_layout import WideDemandLayout

DEMAND_SHEET_NAME = (
	"Demand"  # CONVENTION: the blank template keeps its data on a sheet with this name
)


class DemandFileReader:
	"""Loads the cells, picks the first layout that recognises the headers, and checks the table."""

	def __init__(self, layouts=None):
		# the long layout goes first because a long file also has a timestamp column
		self._layouts = layouts or [LongDemandLayout(), WideDemandLayout()]

		return

	def read(self, path, unit=defaults.UPLOAD_DEFAULT_UNIT):
		# the engine never sees the file, only the checked table
		frame = self._load_cells(Path(path))
		layout = self._layout_for(frame)

		return UploadedDemandTable.from_wide(layout.to_wide(frame), unit)

	def _load_cells(self, path):
		# every cell is read as it is written; the layout turns text into dates and numbers
		if not path.is_file():
			raise DemandFileError([f"The file {path.name} could not be found."])

		suffix = path.suffix.lower()
		if suffix == ".csv":
			frame = self._read_csv(path)
		elif suffix == ".xlsx":
			frame = self._read_excel(path)
		else:
			raise DemandFileError([f"The file {path.name} must be a csv or xlsx file."])

		if frame.shape[1] == 0:
			raise DemandFileError(["The file is empty."])

		return frame

	@staticmethod
	def _read_csv(path):
		# an empty file has nothing to parse, which pandas reports as an error
		try:
			return pd.read_csv(path, dtype=str, keep_default_na=False)
		except pd.errors.EmptyDataError:
			return pd.DataFrame()

	@staticmethod
	def _read_excel(path):
		# the "Demand" sheet when the file has one, otherwise the first sheet
		with pd.ExcelFile(path) as workbook:  # closed afterwards so the file is not left locked
			sheets = workbook.sheet_names
			sheet = DEMAND_SHEET_NAME if DEMAND_SHEET_NAME in sheets else sheets[0]

			return pd.read_excel(workbook, sheet_name=sheet, dtype=object)

	def _layout_for(self, frame):
		# say what is expected, because the headers are the only clue the engineer needs
		for layout in self._layouts:
			if layout.matches(frame.columns):
				return layout

		raise DemandFileError(
			[
				(
					"I could not tell which layout the file uses. Either give a timestamp column "
					"and one column per house, or give house_id, timestamp and watt_hours columns."
				)
			]
		)
