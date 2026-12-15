"""Measured or imported demand, used in place of the synthetic sliders (assumption B2)."""

from backend.app.engine.demand_file_error import DemandFileError
from backend.app.engine.demand_profile_source import DemandProfileSource


class UploadedDemandSource(DemandProfileSource):
	"""Hands the engine the numbers from a checked upload. House j is column j of the file."""

	def __init__(self, uploaded_table):
		# the table already passed every file check, so only the match to the village is left
		self._table = uploaded_table

		return

	def demand_for_days(self, population, time_axis, first_day, stop_day):
		# only the chosen days are matched, so a huge run can go a chunk at a time
		self._check_house_count(population)
		hours = time_axis.hours_in_days(first_day, stop_day)

		return self._table.values_for(time_axis, hours)

	def _check_house_count(self, population):
		# the file's columns pair with houses by position, so the counts have to match
		if population.count != self._table.house_count:
			raise DemandFileError(
				[
					(
						f"The file has {self._table.house_count} houses but the village has "
						f"{population.count}. Change the number of houses or upload a matching file."
					)
				]
			)

		return
