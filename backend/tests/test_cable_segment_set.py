"""Checks a set of cable segments against hand calculations and for many hours at once."""

import numpy as np
import pytest

from backend.app.engine.cable_catalogue import CableCatalogue
from backend.app.engine.cable_segment_set import CableSegmentSet
from backend.app.engine.cable_type import CableType

# 2.5 mm2 copper is 0.00688 ohm/m and 10 mm2 copper is 0.00172 ohm/m (warm factor 1)
CATALOGUE = CableCatalogue(
	[
		CableType("thin", "copper", 2.5, 0.0172, 22.0, 18.0, 1.0),
		CableType("thick", "copper", 10.0, 0.0172, 52.0, 65.0, 1.0),
	]
)


def two_segments():
	# segment 0: 100 m of thin cable; segment 1: 50 m of thick cable
	return CableSegmentSet(CATALOGUE, [100.0, 50.0], [0, 1])


def test_loop_resistance_of_each_segment_matches_the_hand_calculation():
	# thin: 2 x 100 x 0.00688 = 1.376; thick: 2 x 50 x 0.00172 = 0.172
	assert two_segments().loop_resistance_ohms().tolist() == pytest.approx([1.376, 0.172])


def test_loss_is_current_squared_times_loop_resistance_for_each_segment():
	loss = two_segments().loss_watts(np.array([10.0, 10.0]))

	assert loss.tolist() == pytest.approx([137.6, 17.2])


def test_voltage_drop_is_current_times_loop_resistance_whichever_way_the_current_flows():
	drop = two_segments().voltage_drop_volts(np.array([-10.0, 10.0]))

	assert drop.tolist() == pytest.approx([13.76, 1.72])


def test_a_whole_run_of_hours_is_worked_out_in_one_go():
	currents = np.array([[0.0, 0.0], [10.0, 10.0], [-5.0, 20.0]])
	loss = two_segments().loss_watts(currents)

	assert loss.shape == (3, 2)
	assert loss[1].tolist() == pytest.approx([137.6, 17.2])
	assert loss[2].tolist() == pytest.approx([34.4, 68.8])


def test_loading_is_the_share_of_the_cable_current_limit_in_use():
	loading = two_segments().loading_fraction(np.array([11.0, -26.0]))

	assert loading.tolist() == pytest.approx([0.5, 0.5])


def test_a_segment_over_its_limit_is_flagged_and_one_exactly_at_it_is_not():
	over = two_segments().exceeds_limit(np.array([[22.0, 52.0], [22.01, 52.01]]))

	assert over.tolist() == [[False, False], [True, True]]


def test_the_capital_cost_adds_up_every_segment():
	segments = two_segments()

	assert segments.cost_rand_each().tolist() == pytest.approx([1800.0, 3250.0])
	assert segments.capital_cost_rand() == pytest.approx(5050.0)


def test_switching_every_segment_to_one_cable_leaves_the_original_alone():
	segments = two_segments()
	all_thick = segments.with_uniform_cable("thick")

	assert all_thick.cable_indices().tolist() == [1, 1]
	assert segments.cable_indices().tolist() == [0, 1]
	assert all_thick.lengths_metres().tolist() == [100.0, 50.0]


def test_uniform_builds_one_cable_for_all_lengths():
	segments = CableSegmentSet.uniform(CATALOGUE, [10.0, 20.0, 30.0], "thin")

	assert segments.count == 3
	assert segments.cable_indices().tolist() == [0, 0, 0]


def test_the_returned_arrays_are_copies():
	segments = two_segments()
	segments.lengths_metres()[:] = 0.0
	segments.cable_indices()[:] = 9

	assert segments.lengths_metres().tolist() == [100.0, 50.0]


@pytest.mark.parametrize(
	"lengths, indices",
	[
		([0.0], [0]),
		([-1.0], [0]),
		([np.nan], [0]),
		([10.0], [2]),
		([10.0], [-1]),
		([10.0, 20.0], [0]),
		([], []),
	],
)
def test_bad_lengths_or_cable_positions_are_refused(lengths, indices):
	with pytest.raises(ValueError):
		CableSegmentSet(CATALOGUE, lengths, indices)


def test_current_for_the_wrong_number_of_segments_is_refused():
	with pytest.raises(ValueError, match="the 2 segments"):
		two_segments().loss_watts(np.zeros(3))


def test_a_hundred_thousand_segments_for_a_day_are_one_array_operation():
	lengths = np.full(100_000, 30.0)
	segments = CableSegmentSet(CATALOGUE, lengths, np.zeros(100_000, dtype=int))
	loss = segments.loss_watts(np.ones((24, 100_000)))

	assert loss.shape == (24, 100_000)
	assert loss[0, 0] == pytest.approx(2 * 30.0 * 0.00688)
