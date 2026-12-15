"""Checks that appliance ownership is handed out in exact percentages per cohort."""

import numpy as np
import pytest

from backend.app.engine.cohort_population_builder import CohortPopulationBuilder
from backend.app.engine.cohort_specification import CohortSpecification


def cohort(name, share_percent, fridge_percent, tv_percent):
	return CohortSpecification(
		name=name,
		share_percent=share_percent,
		pv_rated_peak_watts=60.0,
		battery_capacity_watt_hours=90.0,
		fridge_ownership_percent=fridge_percent,
		tv_ownership_percent=tv_percent,
	)


def build(cohorts, house_count=400, seed=1):
	return CohortPopulationBuilder().build(cohorts, house_count=house_count, seed=seed)


def owners_in_cohort(population, owns, cohort_name):
	return int(owns[population.houses_in_cohort(cohort_name)].sum())


def test_each_cohort_gets_exactly_its_percentage_of_fridge_owners():
	# 240 houses at 25% is exactly 60 fridges; 160 houses at 50% is exactly 80
	population = build([cohort("Small", 60.0, 25.0, 0.0), cohort("Large", 40.0, 50.0, 0.0)])

	assert owners_in_cohort(population, population.owns_fridge, "Small") == 60
	assert owners_in_cohort(population, population.owns_fridge, "Large") == 80


def test_each_cohort_gets_exactly_its_percentage_of_tv_owners():
	population = build([cohort("Small", 60.0, 0.0, 10.0), cohort("Large", 40.0, 0.0, 75.0)])

	assert owners_in_cohort(population, population.owns_tv, "Small") == 24
	assert owners_in_cohort(population, population.owns_tv, "Large") == 120


def test_zero_percent_means_nobody_and_one_hundred_percent_means_everybody():
	population = build([cohort("None", 50.0, 0.0, 100.0), cohort("All", 50.0, 100.0, 0.0)])

	assert owners_in_cohort(population, population.owns_fridge, "None") == 0
	assert owners_in_cohort(population, population.owns_fridge, "All") == 200
	assert owners_in_cohort(population, population.owns_tv, "None") == 200
	assert owners_in_cohort(population, population.owns_tv, "All") == 0


def test_a_percentage_that_does_not_divide_evenly_is_rounded_to_whole_houses():
	# 7 houses at 50%: 3.5 owners rounds to 4 (the spare house goes to the owners; assumption B6)
	population = build([cohort("Only", 100.0, 50.0, 50.0)], house_count=7)

	assert population.count_with_fridge() == 4


def test_the_same_seed_gives_the_same_owners_and_a_new_seed_gives_different_ones():
	cohorts = [cohort("Only", 100.0, 30.0, 30.0)]

	assert (
		build(cohorts, seed=5).owns_fridge.tolist() == build(cohorts, seed=5).owns_fridge.tolist()
	)
	assert (
		build(cohorts, seed=5).owns_fridge.tolist() != build(cohorts, seed=6).owns_fridge.tolist()
	)


def test_owning_a_fridge_and_owning_a_tv_are_chosen_independently():
	population = build([cohort("Only", 100.0, 50.0, 50.0)])

	assert population.owns_fridge.tolist() != population.owns_tv.tolist()
	assert np.logical_and(population.owns_fridge, population.owns_tv).sum() > 0
	assert np.logical_and(population.owns_fridge, ~population.owns_tv).sum() > 0


def test_owners_are_spread_through_the_village_not_the_first_houses():
	population = build([cohort("Only", 100.0, 50.0, 50.0)])

	assert population.owns_fridge[:100].sum() == pytest.approx(50, abs=20)


def test_a_cohort_with_no_houses_is_skipped_without_error():
	tiny = [cohort("Main", 99.9, 20.0, 20.0), cohort("Rare", 0.1, 100.0, 100.0)]
	population = build(tiny, house_count=50)

	assert population.count_in_cohort("Rare") == 0


def test_a_hundred_thousand_houses_still_build_quickly_with_ownership():
	import time

	started = time.perf_counter()
	population = build(
		[cohort("A", 60.0, 20.0, 40.0), cohort("B", 40.0, 50.0, 60.0)], house_count=100_000
	)

	assert time.perf_counter() - started < 1.5
	assert population.count_with_fridge() == 12_000 + 20_000
