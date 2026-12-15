"""Reads an uploaded csv or Excel demand file into an UploadedDemandTable (assumption B5)."""

from backend.app import defaults
from backend.app.engine.demand_file_error import DemandFileError
from backend.app.engine.long_demand_layout import LongDemandLayout
from backend.app.engine.tabular_file_reader import TabularFileReader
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
		self._cells = TabularFileReader(DemandFileError, DEMAND_SHEET_NAME)

		return

	def read(self, path, unit=defaults.UPLOAD_DEFAULT_UNIT):
		# the engine never sees the file, only the checked table
		frame = self._cells.load(path)
		layout = self._layout_for(frame)

		return UploadedDemandTable.from_wide(layout.to_wide(frame), unit)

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
