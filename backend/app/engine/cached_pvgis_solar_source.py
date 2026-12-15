"""Measured-data solar source: reads the PVGIS file saved for the village location (assumption C1)."""

from backend.app.engine.pvgis_typical_year import PvgisTypicalYear
from backend.app.engine.solar_profile_source import SolarProfileSource


class SolarDataMissingError(Exception):
	"""Raised when no PVGIS file has been saved for a location yet."""


class CachedPvgisSolarSource(SolarProfileSource):
	"""Serves the typical year built from a downloaded PVGIS file. Never goes online."""

	label = "PVGIS hourly data (typical year)"

	def __init__(self, typical_year):
		# the typical year does the work; this class only fits it to the shared interface
		self._typical_year = typical_year

		return

	@classmethod
	def from_cache(cls, cache, latitude_degrees, longitude_degrees):
		# plain message so the screen can tell the engineer to download the data first
		if not cache.contains(latitude_degrees, longitude_degrees):
			raise SolarDataMissingError(
				f"No PVGIS data is saved for {latitude_degrees:.2f}, {longitude_degrees:.2f}. "
				"Download it first, or use the calculated clear-sky source."
			)

		text = cache.read_text(latitude_degrees, longitude_degrees)

		return cls(PvgisTypicalYear.from_json_text(text))

	def hourly_factors(self, time_axis):
		# one value per hour of the run, looked up by calendar hour in the typical year

		return self._typical_year.factors_for(time_axis)
