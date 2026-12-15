"""Checks synthetic demand: shape, the two sliders, repeatability and chunking by days."""

import datetime

import numpy as np
import pytest

from backend.app.engine.cohort_population_builder import CohortPopulationBuilder
from backend.app.engine.cohort_specification import CohortSpecification
from backend.app.engine.routine_library import RoutineLibrary
from backend.app.engine.synthetic_diverse_demand_source import SyntheticDiverseDemandSource
from backend.app.engine.time_axis import TimeAxis

LIBRARY = RoutineLibrary.from_defaults()
TYPICAL_ROW = LIBRARY.hourly_watt_hours_matrix()[LIBRARY.names.index("typical")]
START_DATE = datetime.date(2025, 3, 1)


def make_population(house_count):
	cohort = CohortSpecification(
		name="All", share_percent=100.0, pv_rated_peak_watts=60.0, battery_capacity_watt_hours=90.0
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
	assert varied.std(axis=0).min() > 0.0
