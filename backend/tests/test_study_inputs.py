"""Checks the study inputs: chunks cover the run once, and cohort means are worked out by hand."""

import datetime

import numpy as np
import pytest

from backend.app.engine.cohort_population_builder import CohortPopulationBuilder
from backend.app.engine.cohort_profiles import CohortProfiles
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


def test_chunks_of_whole_days_cover_the_run_once_in_order():
	# 15 days with a 168-hour (7-day) chunk is 7 + 7 + 1 days
	sizes = [demand.shape[0] for demand, _ in inputs().chunks()]
	first_hours = [demand[0, 0] / 1.0 for demand, _ in inputs().chunks()]

	assert sizes == [168, 168, 24]
	assert sum(sizes) == 15 * 24
	assert first_hours[1] == (169.0) * (inputs().population.cohort_index[0] + 1)


def test_every_chunk_has_one_column_per_house_for_demand_and_sun():
	for demand, solar in inputs().chunks():
		assert demand.shape == solar.shape
		assert demand.shape[1] == 10


def test_cohort_profiles_are_the_mean_house_of_each_cohort_hour_by_hour():
	# a cohort's houses all want (c + 1) x (hour + 1), so their mean is that, for every hour of the 15 days
	profiles = inputs().cohort_profiles()
	hours = np.arange(15 * 24)

	assert profiles.names == ("a", "b")
	assert profiles.demand_watt_hours.shape == (360, 2)
	assert profiles.demand_watt_hours[:, 0] == pytest.approx((hours + 1.0) * 1.0)
	assert profiles.demand_watt_hours[:, 1] == pytest.approx((hours + 1.0) * 2.0)
	assert profiles.solar_factors[:, 0] == pytest.approx((hours % 24) / 24.0)


def test_house_counts_are_the_cohort_sizes_after_rounding():
	profiles = inputs().cohort_profiles()

	assert profiles.house_counts.tolist() == [6, 4]


def test_a_cohort_with_no_houses_is_left_out():
	# 5% of 10 houses rounds to nobody, so only cohort a remains
	profiles = inputs(shares=(95.0, 5.0)).cohort_profiles()

	assert inputs(shares=(95.0, 5.0)).population.count_in_cohort("b") == 0
	assert profiles.names == ("a",)
	assert profiles.demand_watt_hours.shape == (360, 1)


def test_the_sun_label_is_passed_on_so_reports_can_name_their_source():
	assert inputs().solar_label == "made up for tests"


def test_misshapen_profiles_and_empty_cohorts_are_refused():
	with pytest.raises(ValueError, match="one column per named cohort"):
		CohortProfiles(("a", "b"), [1, 1], np.zeros((3, 1)), np.zeros((3, 1)))
	with pytest.raises(ValueError, match="at least one"):
		CohortProfiles(("a",), [0], np.zeros((3, 1)), np.zeros((3, 1)))


def test_profiles_are_handed_out_as_copies_and_names_are_looked_up():
	profiles = CohortProfiles(("a", "b"), [1, 2], np.ones((3, 2)), np.ones((3, 2)))
	profiles.demand_watt_hours[:] = 0.0
	profiles.house_counts[:] = 0

	assert profiles.demand_watt_hours.sum() == 6.0
	assert profiles.house_counts.tolist() == [1, 2]
	assert profiles.index_of("b") == 1
	with pytest.raises(ValueError, match="Choose one of: a, b"):
		profiles.index_of("z")
