"""Writes the Excel workbook of one finished study (F1): Inputs, Summary, then the hourly sheets."""

from openpyxl import Workbook
from openpyxl.cell import WriteOnlyCell
from openpyxl.styles import Font

from backend.app.reporting.hourly_table import HourlyTable
from backend.app.reporting.report_sheets import ReportSheets

FONT_NAME = "Arial"  # CONVENTION: a plain professional font on every sheet
VILLAGE_SHEET = "Village hourly"
NAME_COLUMN_WIDTH = 46  # CONVENTION: wide enough for the longest setting path
HOURLY_COLUMN_WIDTH = 22  # CONVENTION: wide enough for the column titles


class ExcelReportWriter:
	"""Lays the already-built rows and tables out in a workbook. It does no engineering calculation."""

	def __init__(self, sheets=None):
		# the row builder can be swapped in a test
		self._sheets = sheets or ReportSheets()

		return

	def write(self, path, request, outcome, software_version, created_text, time_axis=None):
		# write-only mode keeps memory flat even with a hundred hourly sheets
		book = Workbook(write_only=True)
		self._key_value_sheet(
			book, "Inputs", self._sheets.inputs_rows(request, software_version, created_text)
		)
		self._key_value_sheet(book, "Summary", self._sheets.summary_rows(outcome.summary))
		self._hourly_sheets(book, request, outcome, time_axis or request.settings.time_axis())
		book.save(path)

		return

	def _hourly_sheets(self, book, request, outcome, time_axis):
		# the village first, then each sampled house; nothing when no layout could be checked
		if outcome.check is None:
			return

		dispatch = outcome.check.study_result.dispatch
		builder = HourlyTable(time_axis)
		self._table_sheet(book, VILLAGE_SHEET, builder.for_village(dispatch))
		for house_index in outcome.sampled_houses:
			table = builder.for_house(dispatch, house_index)
			self._table_sheet(book, self.house_sheet_name(house_index), table)

		return

	@staticmethod
	def house_sheet_name(house_index):
		# house numbers start at 1 for people, in the order of the houses list

		return f"House {house_index + 1} hourly"

	def _key_value_sheet(self, book, title, rows):
		# two columns, a bold header, and the first row kept in view
		sheet = book.create_sheet(title)
		sheet.column_dimensions["A"].width = NAME_COLUMN_WIDTH
		sheet.column_dimensions["B"].width = NAME_COLUMN_WIDTH
		sheet.freeze_panes = "A2"
		sheet.append(self._header(sheet, ["Name", "Value"]))
		for name, value in rows:
			sheet.append([name, value])

		return

	def _table_sheet(self, book, title, table):
		# a pandas table written row by row, with the header bold and frozen
		sheet = book.create_sheet(title)
		for letter in self._letters(len(table.columns)):
			sheet.column_dimensions[letter].width = HOURLY_COLUMN_WIDTH
		sheet.freeze_panes = "A2"
		sheet.append(self._header(sheet, list(table.columns)))
		for row in table.itertuples(index=False):
			sheet.append(list(row))

		return

	@staticmethod
	def _letters(count):
		# column letters A, B, C ...; hourly tables stay well under 26 columns

		return [chr(ord("A") + position) for position in range(count)]

	@staticmethod
	def _header(sheet, titles):
		# bold cells; write-only sheets need cells made for them
		cells = []
		for title in titles:
			cell = WriteOnlyCell(sheet, value=title)
			cell.font = Font(name=FONT_NAME, bold=True)
			cells.append(cell)

		return cells
