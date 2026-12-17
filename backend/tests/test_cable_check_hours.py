"""Checks the cable check hours by hand on the ramp village of the study examples.

Net power of one house is 50 x (hour of day / 24) - (cohort + 1) x (hour + 1) with 6 houses in cohort 0 and 4 in
cohort 1, so the village total is 20.833 x hour of day - 14 x (hour + 1). It is highest at hour 23 (143.2 Wh)
and lowest at hour 336, the first hour of the last day, which sits in the last chunk of 15 days.
"""

import numpy as np
import pytest

from backend.app.engine.cable_check_hours import CableCheckHours
from backend.app.engine.converter_model import ConverterModel
from backend.app.engine.extreme_hour import ExtremeHour
from backend.tests.study_examples import inputs


def picked(rated=1000.0):
	return CableCheckHours(ConverterModel(1.0, 0.0, rated)).pick(inputs())


def test_the_first_row_is_the_hour_of_most_surplus_and_the_second_the_hour_of_most_deficit():
	study = inputs()
	scale = study.population.cohort_index + 1.0
	surplus_hour = 23
	deficit_hour = 336
	power = picked()

	assert power.shape == (2, 10)
	assert power[0] == pytest.approx(50 * 23 / 24 - scale * (surplus_hour + 1))
	assert power[1] == pytest.approx(0.0 - scale * (deficit_hour + 1))


def test_power_is_held_to_the_converter_rating():
	# the deficit hour wants 337 W or 674 W; a 100 W converter limits both to 100 W
	power = picked(rated=100.0)

	assert power[1] == pytest.approx(-100.0)
	assert power.min() >= -100.0
	assert power.max() <= 100.0


def test_the_picked_hours_are_the_true_extremes_of_the_whole_run():
	# the same answer when the whole run is held in one matrix instead of chunks
	study = inputs()
	whole_demand = np.vstack([demand for demand, _ in study.chunks()])
	whole_solar = np.vstack([solar for _, solar in study.chunks()])
	net = study.population.pv_fleet().output_for(whole_solar) - whole_demand
	totals = net.sum(axis=1)
	power = picked()

	assert power[0] == pytest.approx(net[np.argmax(totals)])
	assert power[1] == pytest.approx(net[np.argmin(totals)])


def test_the_extreme_hour_keeps_the_best_row_across_offers_and_the_earlier_on_a_tie():
	extreme = ExtremeHour()
	extreme.offer(np.array([[1.0], [2.0]]), [1.0, 5.0])
	extreme.offer(np.array([[9.0], [3.0]]), [4.0, 5.0])
	extreme.offer(np.array([[7.0]]), [6.0])

	assert extreme.row().tolist() == [7.0]


def test_a_tie_keeps_the_earlier_hour():
	extreme = ExtremeHour()
	extreme.offer(np.array([[1.0]]), [5.0])
	extreme.offer(np.array([[2.0]]), [5.0])

	assert extreme.row().tolist() == [1.0]


def test_asking_for_the_row_before_anything_was_offered_is_an_error():
	with pytest.raises(ValueError, match="No hours were offered"):
		ExtremeHour().row()


def test_the_row_is_a_copy():
	extreme = ExtremeHour()
	extreme.offer(np.array([[1.0, 2.0]]), [1.0])
	extreme.row()[:] = 0.0

	assert extreme.row().tolist() == [1.0, 2.0]


def test_a_row_is_kept_even_if_the_offered_array_is_changed_afterwards():
	rows = np.array([[1.0, 2.0]])
	extreme = ExtremeHour()
	extreme.offer(rows, [1.0])
	rows[:] = 0.0

	assert extreme.row().tolist() == [1.0, 2.0]


def test_energy_in_a_half_hour_step_is_twice_the_power():
	# 10 Wh in half an hour is 20 W; the surplus row of the ramp village doubles
	study = inputs()
	scale = study.population.cohort_index + 1.0
	power = CableCheckHours(ConverterModel(1.0, 0.0, 1000.0), step_hours=0.5).pick(study)

	assert power[0] == pytest.approx(2 * (50 * 23 / 24 - scale * 24))
