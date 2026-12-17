"""Checks HousePopulation: all houses held as arrays, with the questions asked about them."""

import numpy as np
import pytest

from backend.app.engine.house_population import HousePopulation


def small_population():
	# 2 small houses and 3 large ones, in a mixed order
	return HousePopulation(
		cohort_names=("Small", "Large"),
		cohort_index=[0, 1, 0, 1, 1],
		pv_rated_peak_watts=[60.0, 120.0, 60.0, 120.0, 120.0],
		battery_capacity_watt_hours=[90.0, 180.0, 90.0, 180.0, 180.0],
	)


def lopsided_population():
	# 392 houses in one cohort and 8 in another, to test sampling of small cohorts
	cohort_index = [0] * 392 + [1] * 8

	return HousePopulation(("Big", "Tiny"), cohort_index, [50.0] * 400, [90.0] * 400)


def test_count_is_the_number_of_houses():
	assert small_population().count == 5


def test_houses_in_a_cohort_are_found_by_name():
	population = small_population()

	assert population.count_in_cohort("Large") == 3
	assert population.houses_in_cohort("Small").tolist() == [0, 2]


def test_an_unknown_cohort_name_is_reported():
	with pytest.raises(ValueError, match="no cohort called 'Medium'"):
		small_population().count_in_cohort("Medium")


def test_a_cohort_with_no_houses_is_listed_so_the_screen_can_warn():
	population = HousePopulation(("Small", "Empty"), [0, 0], [60.0, 60.0], [90.0, 90.0])

	assert population.cohort_names_without_houses() == ("Empty",)


def test_the_pv_fleet_has_each_houses_panel():
	assert small_population().pv_fleet().rated_peak_watts.tolist() == [
		60.0,
		120.0,
		60.0,
		120.0,
		120.0,
	]


def test_the_battery_fleet_has_each_houses_capacity_and_takes_battery_settings():
	battery_fleet = small_population().battery_fleet(charge_efficiency=0.8)

	assert battery_fleet.count == 5
	assert battery_fleet.stored_watt_hours.tolist() == [45.0, 90.0, 45.0, 90.0, 90.0]
	assert battery_fleet.charge(np.full(5, 10.0)).tolist() == [10.0] * 5
	assert battery_fleet.stored_watt_hours[0] == pytest.approx(45.0 + 8.0)


def test_each_fleet_is_a_new_object_so_runs_do_not_share_battery_charge():
	population = small_population()
	first = population.battery_fleet()
	first.charge(np.full(5, 10.0))

	assert population.battery_fleet().stored_watt_hours[0] == pytest.approx(45.0)


def test_cohort_numbers_cannot_be_edited_from_outside():
	population = small_population()
	population.cohort_index[0] = 1

	assert population.houses_in_cohort("Small").tolist() == [0, 2]


def test_arrays_of_different_lengths_are_rejected():
	with pytest.raises(ValueError, match="same number of houses"):
		HousePopulation(("A",), [0, 0], [60.0], [90.0, 90.0])


def test_a_cohort_number_with_no_matching_name_is_rejected():
	with pytest.raises(ValueError, match="cohort number outside"):
		HousePopulation(("A",), [0, 1], [60.0, 60.0], [90.0, 90.0])


def test_a_sample_is_spread_across_cohorts_in_proportion():
	# 400 houses: 392 Big and 8 Tiny; a sample of 50 holds 49 and 1
	sample = lopsided_population().select_sample(50, seed=1)

	assert np.count_nonzero(sample < 392) == 49
	assert np.count_nonzero(sample >= 392) == 1


def test_a_small_cohort_is_never_missed_by_a_sample():
	sample = lopsided_population().select_sample(10, seed=1)

	assert np.count_nonzero(sample >= 392) >= 1


def test_a_sample_is_sorted_has_no_repeats_and_repeats_with_the_same_seed():
	population = lopsided_population()
	first = population.select_sample(40, seed=7)

	assert first.tolist() == sorted(set(first.tolist()))
	assert first.tolist() == population.select_sample(40, seed=7).tolist()
	assert first.tolist() != population.select_sample(40, seed=8).tolist()


def test_asking_for_more_houses_than_exist_gives_everyone():
	assert small_population().select_sample(100, seed=1).tolist() == [0, 1, 2, 3, 4]


def test_a_sample_must_hold_at_least_one_house():
	with pytest.raises(ValueError, match="at least 1"):
		small_population().select_sample(0, seed=1)


def test_new_equipment_is_given_to_every_house_of_the_named_cohorts_only():
	# Small gets 10 W and 20 Wh, Large is not named and keeps what it had
	original = small_population()
	changed = original.with_equipment(["Small"], [10.0], [20.0])

	assert changed.pv_fleet().rated_peak_watts.tolist() == [10.0, 120.0, 10.0, 120.0, 120.0]
	# a new battery starts half full
	assert changed.battery_fleet().stored_watt_hours.tolist() == [10.0, 90.0, 10.0, 90.0, 90.0]
	assert changed.cohort_index.tolist() == original.cohort_index.tolist()


def test_giving_new_equipment_does_not_change_the_original_population():
	original = small_population()
	original.with_equipment(["Small", "Large"], [1.0, 2.0], [3.0, 4.0])

	assert original.pv_fleet().rated_peak_watts.tolist() == [60.0, 120.0, 60.0, 120.0, 120.0]


def test_new_equipment_must_come_with_one_size_per_cohort_and_a_real_cohort():
	with pytest.raises(ValueError):
		small_population().with_equipment(["Small", "Large"], [1.0], [2.0, 3.0])
	with pytest.raises(ValueError, match="no cohort called 'Nope'"):
		small_population().with_equipment(["Nope"], [1.0], [2.0])


def test_appliance_ownership_is_kept_when_equipment_changes():
	owners = HousePopulation(
		("A",), [0, 0], [1.0, 1.0], [1.0, 1.0], owns_fridge=[True, False], owns_tv=[False, True]
	)
	changed = owners.with_equipment(["A"], [5.0], [6.0])

	assert changed.owns_fridge.tolist() == [True, False]
	assert changed.owns_tv.tolist() == [False, True]
