"""Checks that a population knows which houses own a fridge and which own a TV."""

import numpy as np
import pytest

from backend.app.engine.house_population import HousePopulation


def population_with_appliances(**changes):
	# four houses: houses 0 and 1 have a fridge, houses 1 and 3 have a TV
	settings = {
		"cohort_names": ("All",),
		"cohort_index": [0, 0, 0, 0],
		"pv_rated_peak_watts": [60.0] * 4,
		"battery_capacity_watt_hours": [90.0] * 4,
		"owns_fridge": [True, True, False, False],
		"owns_tv": [False, True, False, True],
	}
	settings.update(changes)

	return HousePopulation(**settings)


def test_the_population_remembers_who_owns_what():
	population = population_with_appliances()

	assert population.owns_fridge.tolist() == [True, True, False, False]
	assert population.owns_tv.tolist() == [False, True, False, True]


def test_owners_can_be_counted():
	population = population_with_appliances()

	assert population.count_with_fridge() == 2
	assert population.count_with_tv() == 2


def test_if_ownership_is_not_given_nobody_owns_anything():
	population = HousePopulation(("All",), [0, 0], [60.0, 60.0], [90.0, 90.0])

	assert population.owns_fridge.tolist() == [False, False]
	assert population.owns_tv.tolist() == [False, False]


def test_ownership_cannot_be_edited_from_outside():
	population = population_with_appliances()
	population.owns_fridge[2] = True

	assert population.count_with_fridge() == 2


def test_ownership_arrays_must_match_the_number_of_houses():
	with pytest.raises(ValueError, match="same number of houses"):
		population_with_appliances(owns_tv=[True, False])


def test_ownership_is_stored_as_yes_or_no():
	assert population_with_appliances().owns_fridge.dtype == np.bool_
