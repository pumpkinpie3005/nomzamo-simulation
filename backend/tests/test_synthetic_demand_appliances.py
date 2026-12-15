"""Checks that fridge and TV owners use more energy than other houses (assumption B14)."""

import datetime

import numpy as np
import pytest

from backend.app.engine.cohort_population_builder import CohortPopulationBuilder
from backend.app.engine.cohort_specification import CohortSpecification
from backend.app.engine.routine_library import RoutineLibrary
from backend.app.engine.synthetic_diverse_demand_source import SyntheticDiverseDemandSource
from backend.app.engine.time_axis import TimeAxis

LIBRARY = RoutineLibrary.from_defaults()
TYPICAL_NUMBER = LIBRARY.names.index("typical")
TYPICAL_ROW = LIBRARY.hourly_watt_hours_matrix()[TYPICAL_NUMBER]
TYPICAL_TV_EXTRA = LIBRARY.tv_extra_watt_hours_matrix()[TYPICAL_NUMBER]
FRIDGE_ROW = LIBRARY.fridge_hourly_watt_hours()
ONE_DAY = TimeAxis.for_days(datetime.date(2025, 3, 1), 1)
THREE_DAYS = TimeAxis.for_days(datetime.date(2025, 3, 1), 3)


def make_population(fridge_percent, tv_percent, house_count=40):
	cohort = CohortSpecification(
		name="All",
		share_percent=100.0,
		pv_rated_peak_watts=60.0,
		battery_capacity_watt_hours=90.0,
		fridge_ownership_percent=fridge_percent,
		tv_ownership_percent=tv_percent,
	)

	return CohortPopulationBuilder().build([cohort], house_count=house_count, seed=1)


def demand_of(population, time_axis=ONE_DAY, routine_diversity=0.0, load_size_diversity=0.0):
	source = SyntheticDiverseDemandSource(LIBRARY, routine_diversity, load_size_diversity, seed=1)

	return source.demand_for(population, time_axis)


def test_a_house_with_no_appliances_uses_only_the_lights_and_phone_routine():
	demand = demand_of(make_population(0.0, 0.0))

	assert np.allclose(demand, TYPICAL_ROW[:, None])


def test_a_tv_owner_uses_the_routine_plus_the_tv_extra_and_others_do_not():
	population = make_population(0.0, 50.0)
	demand = demand_of(population)

	assert np.allclose(demand[:, population.owns_tv], (TYPICAL_ROW + TYPICAL_TV_EXTRA)[:, None])
	assert np.allclose(demand[:, ~population.owns_tv], TYPICAL_ROW[:, None])


def test_a_fridge_owner_uses_the_routine_plus_the_fridge_load_and_others_do_not():
	population = make_population(50.0, 0.0)
	demand = demand_of(population)

	assert np.allclose(demand[:, population.owns_fridge], (TYPICAL_ROW + FRIDGE_ROW)[:, None])
	assert np.allclose(demand[:, ~population.owns_fridge], TYPICAL_ROW[:, None])


def test_a_house_with_both_appliances_gets_both_extras():
	population = make_population(100.0, 100.0)

	assert np.allclose(
		demand_of(population), (TYPICAL_ROW + TYPICAL_TV_EXTRA + FRIDGE_ROW)[:, None]
	)


def test_the_village_total_equals_the_sum_of_what_each_kind_of_house_uses():
	population = make_population(25.0, 50.0)
	expected = (
		population.count * TYPICAL_ROW.sum()
		+ population.count_with_tv() * TYPICAL_TV_EXTRA.sum()
		+ population.count_with_fridge() * FRIDGE_ROW.sum()
	)

	assert demand_of(population).sum() == pytest.approx(expected)


def test_a_fridge_owner_uses_far_more_energy_in_a_day_than_a_house_without_one():
	# the paper's fridge system is about ten times the lighting-and-phone system
	population = make_population(50.0, 0.0)
	daily = demand_of(population).sum(axis=0)

	assert daily[population.owns_fridge].min() > 5 * daily[~population.owns_fridge].max()


def test_the_load_size_slider_scales_the_appliance_load_too():
	population = make_population(100.0, 100.0, house_count=200)
	spread = demand_of(population, load_size_diversity=1.0).sum(axis=0)
	full_day = (TYPICAL_ROW + TYPICAL_TV_EXTRA + FRIDGE_ROW).sum()

	assert spread.mean() == pytest.approx(full_day, rel=0.1)
	assert spread.std() > 0.2 * full_day


def test_ownership_does_not_change_which_routine_a_house_follows():
	# the same seed gives the same routine draws whether or not houses own appliances
	plain = demand_of(make_population(0.0, 0.0), THREE_DAYS, routine_diversity=1.0)
	owners = demand_of(make_population(100.0, 0.0), THREE_DAYS, routine_diversity=1.0)

	assert np.allclose(owners - plain, np.tile(FRIDGE_ROW, 3)[:, None])


def test_running_in_chunks_of_days_still_matches_one_run_with_ownership():
	population = make_population(30.0, 40.0)
	source = SyntheticDiverseDemandSource(LIBRARY, 1.0, 0.5, seed=1)
	whole = source.demand_for(population, THREE_DAYS)
	chunks = [source.demand_for_days(population, THREE_DAYS, day, day + 1) for day in range(3)]

	assert (np.vstack(chunks) == whole).all()


def test_the_tv_extra_follows_the_routine_the_house_chose_that_day():
	# with routines mixed, every house-day must get the TV extra that belongs to its own routine
	plain = demand_of(make_population(0.0, 0.0, house_count=60), THREE_DAYS, routine_diversity=1.0)
	with_tv = demand_of(
		make_population(0.0, 100.0, house_count=60), THREE_DAYS, routine_diversity=1.0
	)
	shapes = LIBRARY.hourly_watt_hours_matrix()
	extras = LIBRARY.tv_extra_watt_hours_matrix()
	routines_seen = set()

	for day in range(3):
		for house in range(60):
			day_rows = slice(day * 24, day * 24 + 24)
			routine = int(np.flatnonzero((shapes == plain[day_rows, house]).all(axis=1))[0])
			routines_seen.add(routine)

			assert np.allclose(with_tv[day_rows, house] - plain[day_rows, house], extras[routine])

	assert len(routines_seen) == len(LIBRARY.names)
