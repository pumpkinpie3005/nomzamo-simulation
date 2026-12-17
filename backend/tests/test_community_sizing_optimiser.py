"""Checks cohort-level sizing by hand. Cohort A needs 10 Wh in hour 0 and cohort B 10 Wh in hour 1; the sun shines in both.

Prices make panels cost 1 R per watt and batteries so much that none is bought, so the answers are about panels only.
"""

import numpy as np
import pytest

from backend.app.engine.community_sizing_optimiser import CommunitySizingOptimiser
from backend.app.engine.cost_assumptions import CostAssumptions
from backend.app.engine.pooled_network import PooledNetwork

COSTS = CostAssumptions(
	pv_rand_per_watt=1.0,
	pv_lifetime_years=1,
	battery_rand_per_watt_hour=1000.0,
	battery_lifetime_years=1,
	discount_rate=0.0,
)
DEMAND = np.array([[10.0, 0.0], [0.0, 10.0]])
SUN = np.ones((2, 2))


def size(efficiency=0.8, limit=1000.0, counts=(1, 1)):
	optimiser = CommunitySizingOptimiser(COSTS)

	return optimiser.optimise(DEMAND, SUN, counts, PooledNetwork(efficiency, limit), 0.0)


def test_standing_alone_each_cohort_needs_a_panel_for_its_own_load():
	result = size()

	assert result.standalone_panel_watts.tolist() == pytest.approx([10.0, 10.0], abs=1e-6)
	assert result.standalone_cost_rand() == pytest.approx(20.0, abs=1e-5)


def test_linked_cohorts_lend_each_other_their_idle_sun():
	# each panel makes sun in both hours, so A's spare hour-1 sun reaches B and B's spare hour-0 sun reaches A:
	# by symmetry P + 0.8 P = 10 W, so both panels shrink to 10 / 1.8 W
	result = size()

	assert result.linked_panel_watts.tolist() == pytest.approx([10 / 1.8, 10 / 1.8], abs=1e-6)
	assert result.linked_cost_rand() == pytest.approx(20 / 1.8, abs=1e-5)
	assert result.saving_rand() == pytest.approx(20 - 20 / 1.8, abs=1e-5)
	assert result.saving_share() == pytest.approx(1 - 1 / 1.8, abs=1e-6)


def test_a_small_transfer_limit_makes_each_cohort_keep_more_panel():
	# at most 5 Wh sent per hour arrives as 4 Wh, so each cohort needs 10 - 4 = 6 W of its own
	result = size(limit=5.0)

	assert result.linked_panel_watts.tolist() == pytest.approx([6.0, 6.0], abs=1e-6)
	assert result.saving_rand() == pytest.approx(8.0, abs=1e-5)


def test_no_transfer_room_means_no_saving():
	result = size(limit=0.0)

	assert result.saving_rand() == pytest.approx(0.0, abs=1e-5)


def test_a_lossier_network_saves_less():
	assert size(efficiency=0.5).saving_rand() < size(efficiency=0.9).saving_rand()


def test_more_houses_in_the_sending_cohort_mean_less_is_needed_from_each():
	# with two houses in A, B's single house cannot feed both A houses enough, so A keeps its own 10 W panels and
	# B needs none (A's spare sun, 2 x 10 Wh sent, arrives as 16 Wh for B): the village pays 20 R instead of 30 R
	result = size(counts=(2, 1))

	assert result.linked_panel_watts.tolist() == pytest.approx([10.0, 0.0], abs=1e-6)
	assert result.standalone_cost_rand() == pytest.approx(30.0, abs=1e-5)
	assert result.linked_cost_rand() == pytest.approx(20.0, abs=1e-5)


def test_linking_never_costs_more_than_standing_alone():
	for efficiency in (0.3, 0.7, 1.0):
		for limit in (0.0, 3.0, 1000.0):
			assert size(efficiency, limit).saving_rand() >= -1e-6


def test_the_arrays_handed_out_are_copies():
	result = size()
	result.linked_panel_watts[:] = 0.0
	result.standalone_panel_watts[:] = 0.0

	assert result.linked_panel_watts.tolist() == pytest.approx([10 / 1.8, 10 / 1.8], abs=1e-6)
	assert result.standalone_panel_watts.tolist() == pytest.approx([10.0, 10.0], abs=1e-6)


def test_an_all_zero_village_has_no_saving_share():
	optimiser = CommunitySizingOptimiser(COSTS)
	result = optimiser.optimise(np.zeros((2, 2)), SUN, (1, 1), PooledNetwork(0.8, 10.0), 0.0)

	assert result.saving_share() == 0.0


def test_misshapen_inputs_are_refused():
	with pytest.raises(ValueError, match="one house count per cohort"):
		CommunitySizingOptimiser(COSTS).optimise(
			DEMAND, SUN, (1, 1, 1), PooledNetwork(0.8, 10.0), 0.0
		)


def test_a_battery_must_end_the_day_as_full_as_it_started():
	# one cohort: sun only in hour 0, 10 Wh wanted in hour 1, battery priced at 0.1 R per Wh.
	# The battery may not end below its start, so it must refill what it gives out: discharge 10 Wh costs
	# 10 / 0.95 stored, which needs 10 / 0.95 / 0.95 / ... = 10 / 0.9025 Wh of panel output;
	# the full-after-charging rule 0.5 C + 0.95 x 11.0803 <= C then gives C = 21.0526 Wh
	costs = CostAssumptions(
		pv_rand_per_watt=1.0,
		pv_lifetime_years=1,
		battery_rand_per_watt_hour=0.1,
		battery_lifetime_years=1,
		discount_rate=0.0,
	)
	result = CommunitySizingOptimiser(costs).optimise(
		np.array([[0.0], [10.0]]), np.array([[1.0], [0.0]]), (1,), PooledNetwork(1.0, 0.0), 0.0
	)

	assert result.linked_panel_watts[0] == pytest.approx(10 / 0.9025, abs=1e-5)
	assert result.linked_battery_watt_hours[0] == pytest.approx(21.052632, abs=1e-4)
