"""Checks that cohort shares are expanded into the right houses, repeatably and quickly."""

import time

import numpy as np
import pytest

from backend.app.engine.cohort_population_builder import CohortPopulationBuilder
from backend.app.engine.cohort_specification import CohortSpecification


def cohort(name, share_percent, pv=60.0, battery=90.0):
	return CohortSpecification(
		name=name,
		share_percent=share_percent,
		pv_rated_peak_watts=pv,
		battery_capacity_watt_hours=battery,
	)


def two_cohorts():
	return [
		cohort("Small", 60.0, pv=60.0, battery=90.0),
		cohort("Large", 40.0, pv=120.0, battery=180.0),
	]


def test_shares_become_whole_numbers_of_houses():
	population = CohortPopulationBuilder().build(two_cohorts(), house_count=400, seed=1)

	assert population.count == 400
	assert population.count_in_cohort("Small") == 240
	assert population.count_in_cohort("Large") == 160


def test_every_house_gets_the_equipment_of_its_cohort():
	population = CohortPopulationBuilder().build(two_cohorts(), house_count=400, seed=1)
	large = population.houses_in_cohort("Large")

	assert set(population.pv_fleet().rated_peak_watts[large]) == {120.0}
	assert set(population.battery_fleet().stored_watt_hours[large]) == {90.0}  # 180 Wh at half full


def test_counts_add_up_to_the_village_even_when_shares_do_not_divide_evenly():
	thirds = [cohort("A", 33.33), cohort("B", 33.33), cohort("C", 33.34)]
	population = CohortPopulationBuilder().build(thirds, house_count=101, seed=1)

	assert population.count == 101


def test_the_same_seed_gives_the_same_houses_in_the_same_places():
	builder = CohortPopulationBuilder()
	first = builder.build(two_cohorts(), house_count=400, seed=5)
	second = builder.build(two_cohorts(), house_count=400, seed=5)

	assert first.cohort_index.tolist() == second.cohort_index.tolist()


def test_a_different_seed_mixes_the_houses_differently_but_keeps_the_counts():
	builder = CohortPopulationBuilder()
	first = builder.build(two_cohorts(), house_count=400, seed=5)
	second = builder.build(two_cohorts(), house_count=400, seed=6)

	assert first.cohort_index.tolist() != second.cohort_index.tolist()
	assert second.count_in_cohort("Small") == 240


def test_cohorts_are_mixed_through_the_village_not_laid_out_in_blocks():
	population = CohortPopulationBuilder().build(two_cohorts(), house_count=400, seed=1)

	assert set(population.cohort_index[:100].tolist()) == {0, 1}


def test_a_cohort_too_small_to_get_a_house_is_reported():
	tiny = [cohort("Main", 99.9), cohort("Rare", 0.1)]
	population = CohortPopulationBuilder().build(tiny, house_count=50, seed=1)

	assert population.cohort_names_without_houses() == ("Rare",)


def test_a_village_needs_at_least_one_house():
	with pytest.raises(ValueError, match="at least one house"):
		CohortPopulationBuilder().build(two_cohorts(), house_count=0, seed=1)


def test_at_least_one_cohort_is_needed():
	with pytest.raises(ValueError, match="at least one cohort"):
		CohortPopulationBuilder().build([], house_count=10, seed=1)


def test_a_hundred_thousand_houses_build_in_well_under_a_second():
	# scalability: building is one pass over the houses (assumption B1)
	started = time.perf_counter()
	population = CohortPopulationBuilder().build(two_cohorts(), house_count=100_000, seed=1)
	elapsed_seconds = time.perf_counter() - started

	assert population.count == 100_000
	assert np.count_nonzero(population.cohort_index == 0) == 60_000
	assert elapsed_seconds < 1.0
