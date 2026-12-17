"""One zip with the hours of every house as its own CSV file, plus the village total (F1)."""

import zipfile
from pathlib import Path

from backend.app import defaults
from backend.app.engine.cancel_token import NEVER_CANCELLED
from backend.app.reporting.hourly_table import HourlyTable

VILLAGE_FILE = "village_hourly.csv"  # CONVENTION: the file with every house added up
NO_LAYOUT_FILE = "README.txt"  # CONVENTION: explains an empty export


class ZippedHouseCsv:
	"""Houses are recorded a few at a time, so memory stays flat however many houses the village has."""

	def __init__(self, houses_per_pass=defaults.CSV_HOUSES_PER_PASS):
		# each pass repeats the hour-by-hour check once, so a bigger pass means fewer repeats and more memory
		if houses_per_pass < 1:
			raise ValueError("At least one house must be recorded in each pass.")
		self._houses_per_pass = houses_per_pass

		return

	def write(self, path, pipeline, inputs, layout_requests, token=NEVER_CANCELLED):
		# the file is built under a temporary name and only given its real name when it is complete
		path = Path(path)
		partial = path.with_name(path.name + ".part")
		try:
			with zipfile.ZipFile(partial, "w", zipfile.ZIP_DEFLATED) as archive:
				self._fill(archive, pipeline, inputs, layout_requests, token)
			partial.replace(path)
		finally:
			partial.unlink(missing_ok=True)

		return path

	def _fill(self, archive, pipeline, inputs, layout_requests, token):
		# size once, then record the houses in passes
		plan = pipeline.plan(inputs, layout_requests, token)
		if not plan.has_layout():
			archive.writestr(
				NO_LAYOUT_FILE, "No layout could be built, so there are no hours to export.\n"
			)

			return
		table = HourlyTable(inputs.time_axis)
		for first in range(0, inputs.population.count, self._houses_per_pass):
			houses = range(first, min(first + self._houses_per_pass, inputs.population.count))
			dispatch = pipeline.check_houses(inputs, plan, houses, token).study_result.dispatch
			if first == 0:
				self._add(archive, VILLAGE_FILE, table.for_village(dispatch))
			for house in houses:
				self._add(archive, self.house_file_name(house), table.for_house(dispatch, house))

		return

	@staticmethod
	def house_file_name(house_index):
		# house numbers start at 1 for people, as in the Excel sheets

		return f"house_{house_index + 1}_hourly.csv"

	@staticmethod
	def _add(archive, name, table):
		# one CSV per file, with the header row
		archive.writestr(name, table.to_csv(index=False))

		return
