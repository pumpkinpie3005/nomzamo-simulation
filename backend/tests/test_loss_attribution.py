"""Checks who is charged for cable loss, by hand and by the rule that the charges add up to the real loss."""

import numpy as np
import pytest

from backend.app.engine.local_first_pass import LocalFirstPass
from backend.app.engine.loss_attribution import LossAttribution
from backend.tests.flow_examples import network_with_lengths, random_network

BUS = 12.0


def attribute(parents, lengths, supply, demand, house_count=None, capacity=None):
	# runs the pass with unlimited capacity unless told otherwise, and returns (attribution, outcome, network)
	network = network_with_lengths(parents, lengths, house_count)
	room = capacity if capacity is not None else np.full(len(parents), np.inf)
	outcome = LocalFirstPass(network, room).run(supply, demand)

	return LossAttribution(network, BUS, 1.0), outcome, network


def test_a_buyer_pays_for_the_seller_side_and_the_buyer_side_cable_in_a_star():
	# seller A and buyer B on 100 m cables (1.376 ohm) around a hub; 10 Wh crosses each: 10 x 1.376 / 144 = 0.0956
	# of every watt-hour is lost on each, so the buyer is charged 0.1911 per watt-hour served
	attribution, outcome, _ = attribute([2, 2, -1], [100.0, 100.0], [10, 0, 0], [0, 10, 0], 2)

	cost = attribution.cost_per_served_watt_hour(outcome)

	assert cost[1] == pytest.approx(2 * 10 * 1.376 / 144)
	assert attribution.total_loss_watt_hours(outcome) == pytest.approx(10 * cost[1])


def test_a_buyer_next_to_the_seller_pays_less_than_one_far_away():
	# hub with seller S (10 m), near buyer N (10 m) and far buyer F (100 m); each buys 5
	attribution, outcome, _ = attribute(
		[3, 3, 3, -1], [10.0, 10.0, 100.0], [10, 0, 0, 0], [0, 5, 5, 0], 3
	)

	cost = attribution.cost_per_served_watt_hour(outcome)

	assert cost[1] < cost[2]
	assert cost[2] > 0


def test_a_buyer_served_inside_its_own_branch_does_not_pay_for_the_trunk():
	# root - X - (Y sells 6, Z buys 4): Y and Z meet at X, so the root cable carries nothing and costs nothing
	attribution, outcome, _ = attribute(
		[-1, 0, 1, 1], [100.0, 10.0, 10.0], [0, 0, 6, 0], [0, 0, 0, 4], 4
	)

	cost = attribution.cost_per_served_watt_hour(outcome)
	rate = attribution.loss_per_watt_hour_on_each_cable(outcome)

	assert rate[1] == pytest.approx(0.0)  # the 100 m trunk above X is idle
	assert cost[3] == pytest.approx(rate[2] + rate[3])


@pytest.mark.parametrize("seed", range(8))
def test_what_buyers_are_charged_adds_up_to_the_loss_in_the_cables(seed):
	# random tree, random sellers and buyers, random capacities: the charges must equal the real loss
	generator = np.random.default_rng(seed)
	network = random_network(60, seed)
	seller = generator.random(60) < 0.4
	supply = np.where(seller, generator.uniform(1, 50, 60), 0.0)
	demand = np.where(seller, 0.0, generator.uniform(0, 30, 60))
	outcome = LocalFirstPass(network, generator.uniform(3, 60, 60)).run(supply, demand)
	attribution = LossAttribution(network, 48.0, 1.0)

	charged = (demand * outcome.served_share * attribution.cost_per_served_watt_hour(outcome)).sum()

	assert charged == pytest.approx(attribution.total_loss_watt_hours(outcome), rel=1e-9, abs=1e-12)
