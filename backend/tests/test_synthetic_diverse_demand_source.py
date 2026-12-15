"""Checks synthetic demand: shape, the two sliders, repeatability and chunking by days."""

import datetime
import time

import numpy as np
import pytest

from backend.app.engine.cohort_population_builder import CohortPopulationBuilder
from backend.app.engine.cohort_specification import CohortSpecification
from backend.app.engine.demand_profile_source import DemandProfileSource
from backend.app.engine.routine_library import RoutineLibrary
from backend.app.engine.study_settings import StudySettings
from backend.app.engine.synthetic_diverse_demand_source import SyntheticDiverseDemandSource
from backend.app.engine.time_axis import TimeAxis

LIBRARY = RoutineLibrary.from_defaults()
TYPICAL_ROW = LIBRARY.hourly_watt_hours_matrix()[LIBRARY.names.index("typical")]
START_DATE = datetime.date(2025, 3, 1)


def make_population(house_count):
	# nobody owns a fridge or TV here, so these tests look at the routines and sliders alone
	cohort = CohortSpecification(
		name="All",
		share_percent=100.0,
		pv_rated_peak_watts=60.0,
		battery_capacity_watt_hours=90.0,
		fridge_ownership_percent=0.0,
		tv_ownership_percent=0.0,
	)

	return CohortPopulationBuilder().build([cohort], house_count=house_count, seed=1)


def make_source(routine_diversity=0.0, load_size_diversity=0.0, seed=1):
	return SyntheticDiverseDemandSource(LIBRARY, routine_diversity, load_size_diversity, seed)


def daily_energy(demand):
	# (days, houses): total Wh each house uses on each day
	return demand.reshape(-1, 24, demand.shape[1]).sum(axis=1)


def test_demand_has_one_row_per_hour_and_one_column_per_house_and_is_never_negative():
	demand = make_source(0.5, 0.5).demand_for(make_population(30), TimeAxis.for_days(START_DATE, 3))

	assert demand.shape == (72, 30)
	assert demand.min() >= 0.0


def test_with_both_sliders_at_zero_every_house_and_every_day_is_the_same_typical_day():
	demand = make_source().demand_for(make_population(10), TimeAxis.for_days(START_DATE, 4))
	one_day = demand[:24]

	assert (demand[:, 0:1] == demand).all()
	assert np.allclose(one_day[:, 0], TYPICAL_ROW)
	assert np.allclose(demand[24:48], one_day)


def test_the_hour_of_day_lines_up_with_the_routine_shape():
	# the evening peak of the typical routine must land at the same hours every day
	demand = make_source().demand_for(make_population(2), TimeAxis.for_days(START_DATE, 2))

	assert demand[19 + 24, 0] == TYPICAL_ROW[19]


def test_the_load_size_slider_changes_how_much_each_house_uses_but_not_when():
	demand = make_source(routine_diversity=0.0, load_size_diversity=1.0).demand_for(
		make_population(2000), TimeAxis.for_days(START_DATE, 2)
	)
	totals = daily_energy(demand)

	assert totals[0].std() > 0.3 * TYPICAL_ROW.sum()
	assert (totals[0] == totals[1]).all()  # each house keeps its size from day to day
	assert np.allclose(
		demand[:24] / demand[:24].sum(axis=0), TYPICAL_ROW[:, None] / TYPICAL_ROW.sum()
	)


def test_load_sizes_average_out_to_the_typical_load():
	# mean-preserving spread: the slider changes the differences, not the average
	demand = make_source(0.0, 1.0).demand_for(
		make_population(5000), TimeAxis.for_days(START_DATE, 1)
	)

	assert daily_energy(demand).mean() == pytest.approx(TYPICAL_ROW.sum(), rel=0.03)


def test_a_larger_load_slider_gives_a_larger_spread():
	axis = TimeAxis.for_days(START_DATE, 1)
	population = make_population(2000)
	spreads = [
		daily_energy(make_source(0.0, slider).demand_for(population, axis)).std()
		for slider in (0.0, 0.3, 0.8)
	]

	assert spreads[0] == 0.0
	assert spreads[0] < spreads[1] < spreads[2]


def test_the_routine_slider_makes_the_same_house_use_different_amounts_on_different_days():
	axis = TimeAxis.for_days(START_DATE, 20)
	population = make_population(100)
	steady = daily_energy(make_source(0.0, 0.0).demand_for(population, axis))
	varied = daily_energy(make_source(1.0, 0.0).demand_for(population, axis))

	assert steady.std(axis=0).max() == 0.0
	# a house with a strong habit may repeat itself for 20 days, but most houses must vary
	assert (varied.std(axis=0) > 0.0).mean() > 0.8


def test_the_same_seed_repeats_exactly_and_a_new_seed_changes_the_village():
	axis = TimeAxis.for_days(START_DATE, 5)
	population = make_population(50)
	first = make_source(0.6, 0.6, seed=3).demand_for(population, axis)

	assert (first == make_source(0.6, 0.6, seed=3).demand_for(population, axis)).all()
	assert not (first == make_source(0.6, 0.6, seed=4).demand_for(population, axis)).all()


def test_cutting_a_run_into_chunks_of_days_gives_the_same_demand():
	axis = TimeAxis.for_days(START_DATE, 10)
	population = make_population(40)
	source = make_source(0.7, 0.7)
	whole = source.demand_for(population, axis)

	assert (source.demand_for_days(population, axis, 2, 5) == whole[2 * 24 : 5 * 24]).all()


def test_a_house_keeps_its_demand_whatever_the_village_size():
	# house number 3 must not change because more houses were added after it
	axis = TimeAxis.for_days(START_DATE, 4)
	small = make_source(0.7, 0.7).demand_for(make_population(10), axis)
	large = make_source(0.7, 0.7).demand_for(make_population(200), axis)

	assert (small == large[:, :10]).all()


def test_the_source_can_be_built_from_the_study_settings():
	settings = StudySettings(
		community_name="Nomzamo",
		house_count=20,
		cohorts=[
			{
				"name": "All",
				"share_percent": 100,
				"pv_rated_peak_watts": 60,
				"battery_capacity_watt_hours": 90,
			}
		],
		start_date=START_DATE,
		day_count=3,
		seed=8,
		routine_diversity=0.4,
		load_size_diversity=0.9,
	)
	population = make_population(20)

	from_settings = SyntheticDiverseDemandSource.from_settings(settings).demand_for(
		population, settings.time_axis()
	)
	by_hand = make_source(0.4, 0.9, seed=8).demand_for(population, settings.time_axis())

	assert (from_settings == by_hand).all()


def test_a_village_of_two_thousand_houses_for_a_year_takes_a_few_seconds_at_most():
	started = time.perf_counter()
	demand = make_source(0.5, 0.5).demand_for(
		make_population(2000), TimeAxis.for_days(START_DATE, 365)
	)
	elapsed_seconds = time.perf_counter() - started

	assert demand.shape == (8760, 2000)
	assert elapsed_seconds < 5.0


def test_an_abstract_demand_source_cannot_be_used_directly():
	with pytest.raises(TypeError):
		DemandProfileSource()
