"""Made-up demand and sun, and a ten-house study, shared by the study pipeline tests."""

import datetime

from backend.app.engine.cohort_population_builder import CohortPopulationBuilder
from backend.app.engine.cohort_specification import CohortSpecification
from backend.app.engine.demand_profile_source import DemandProfileSource
from backend.app.engine.solar_profile_source import SolarProfileSource
from backend.app.engine.study_inputs import StudyInputs
from backend.app.engine.study_settings import StudySettings


class RampDemand(DemandProfileSource):
	"""A house of cohort c (counting from 0) wants (c + 1) x (hour number + 1) Wh in each hour."""

	def demand_for_days(self, population, time_axis, first_day, stop_day):
		hours = time_axis.hours_in_days(first_day, stop_day)
		scale = population.cohort_index + 1.0

		return (hours + 1.0)[:, None] * scale[None, :]


class DaySun(SolarProfileSource):
	"""Output per watt rises through the day: hour of day divided by 24."""

	@property
	def label(self):
		return "made up for tests"

	def hourly_factors(self, time_axis):
		return time_axis.hour_of_day / 24.0


def settings(day_count=15, shares=(60.0, 40.0)):
	cohorts = tuple(
		CohortSpecification(
			name=name,
			share_percent=share,
			pv_rated_peak_watts=50.0,
			battery_capacity_watt_hours=100.0,
		)
		for name, share in zip("ab", shares, strict=True)
	)

	return StudySettings(
		community_name="Test",
		house_count=10,
		cohorts=cohorts,
		start_date=datetime.date(2026, 1, 1),
		day_count=day_count,
	)


def inputs(day_count=15, shares=(60.0, 40.0)):
	study = settings(day_count, shares)
	population = CohortPopulationBuilder().build(study.cohorts, study.house_count, study.seed)

	return StudyInputs(study, population, None, RampDemand(), DaySun())
