"""Builds the inputs of a study from a request: the village, its places, its demand and its sun (T28)."""

from backend.app import defaults
from backend.app.engine.cohort_population_builder import CohortPopulationBuilder
from backend.app.engine.pvgis_cache import PvgisCache
from backend.app.engine.solar_source_selection import choose_solar_source
from backend.app.engine.study_inputs import StudyInputs
from backend.app.engine.synthetic_diverse_demand_source import SyntheticDiverseDemandSource


class StudyInputFactory:
	"""Synthetic demand and measured sun when it is cached, calculated sun when it is not (assumptions B2, C1)."""

	def __init__(self, cache=None):
		# the cache folder can be replaced in tests, so no test needs the internet or a real cache
		self._cache = cache or PvgisCache(defaults.CACHE_DIRECTORY)

		return

	def build(self, request):
		# the same request and seed always give the same village
		settings = request.settings
		locations = request.house_locations()
		population = CohortPopulationBuilder().build(
			settings.cohorts, settings.house_count, settings.seed
		)
		demand = SyntheticDiverseDemandSource.from_settings(settings)
		solar = choose_solar_source(
			self._cache, locations.centre_latitude, locations.centre_longitude
		)

		time_axis = self._time_axis(settings, solar)

		return StudyInputs(settings, population, locations, demand, solar, time_axis=time_axis)

	@staticmethod
	def _time_axis(settings, solar):
		# the run may start at the first sunny hour of day one (assumption C2) instead of at midnight
		axis = settings.time_axis()
		if not settings.start_at_first_solar_hour:
			return axis

		return axis.without_first_hours(solar.first_sunny_hour(axis))
