"""Checks the local-first pass on small trees worked by hand. Energy is in Wh and capacity is unlimited unless said."""

import numpy as np
import pytest

from backend.app.engine.local_first_pass import LocalFirstPass
from backend.tests.flow_examples import network_with_lengths, random_network

BIG = np.inf


def run(parents, supply, demand, capacity=None):
	# returns what each node sold and was served, and the pass outcome
	network = network_with_lengths(parents, [10.0] * (len(parents) - 1))
	room = capacity if capacity is not None else [BIG] * len(parents)
	outcome = LocalFirstPass(network, room).run(supply, demand)

	return np.array(supply) * outcome.sold_share, np.array(demand) * outcome.served_share, outcome


def test_in_a_star_every_seller_and_buyer_meet_at_the_hub():
	# hub (node 3) with houses 0, 1, 2: house 0 offers 10, houses 1 and 2 want 4 and 2
	sold, served, _ = run([3, 3, 3, -1], [10, 0, 0, 0], [0, 4, 2, 0])

	assert sold.tolist() == pytest.approx([6.0, 0, 0, 0])
	assert served.tolist() == pytest.approx([0, 4.0, 2.0, 0])


def test_a_buyer_is_served_by_a_neighbour_before_a_far_seller():
	# root 0 - X 1 - Y 2: Y sells 5, X wants 3, the root wants 4; X is served by Y first, the root gets the 2 left
	sold, served, outcome = run([-1, 0, 1], [0, 0, 5], [4, 3, 0])

	assert sold.tolist() == pytest.approx([0, 0, 5.0])
	assert served.tolist() == pytest.approx([2.0, 3.0, 0])
	assert outcome.matched.tolist() == pytest.approx([2.0, 3.0, 0.0])


def test_edge_flows_show_what_crossed_each_cable():
	_, _, outcome = run([-1, 0, 1], [0, 0, 5], [4, 3, 0])
	up, down = outcome.edge_flows_up_and_down()

	assert up.tolist() == pytest.approx([0.0, 2.0, 5.0])
	assert down.tolist() == [0.0, 0.0, 0.0]


def test_a_buyer_deep_in_the_tree_is_served_from_above_with_flow_coming_down():
	# root sells 6, a buyer two cables down wants 4: the energy goes down both cables
	_, served, outcome = run([-1, 0, 1], [6, 0, 0], [0, 0, 4])
	_, down = outcome.edge_flows_up_and_down()

	assert served.tolist() == pytest.approx([0, 0, 4.0])
	assert down.tolist() == pytest.approx([0.0, 4.0, 4.0])


def test_a_cable_capacity_limits_what_gets_through():
	# the cable above Y takes only 2 Wh, so X is served 2 of its 3
	sold, served, _ = run([-1, 0, 1], [0, 0, 5], [0, 3, 0], capacity=[BIG, BIG, 2.0])

	assert sold.tolist() == pytest.approx([0, 0, 2.0])
	assert served.tolist() == pytest.approx([0, 2.0, 0])


def test_a_capacity_stops_energy_from_reaching_a_buyer_on_the_far_side_of_a_small_cable():
	# the buyer's cable takes 1 Wh, though 4 are wanted and 6 on offer at the root
	_, served, _ = run([-1, 0, 1], [6, 0, 0], [0, 0, 4], capacity=[BIG, BIG, 1.0])

	assert served.tolist() == pytest.approx([0, 0, 1.0])


def test_nothing_happens_with_no_sellers_or_no_buyers():
	sold, served, _ = run([-1, 0, 0], [0, 0, 0], [0, 3, 3])

	assert sold.sum() == 0 and served.sum() == 0


@pytest.mark.parametrize("seed", range(6))
def test_energy_sold_equals_energy_served_on_random_trees_with_random_capacities(seed):
	generator = np.random.default_rng(seed)
	network = random_network(60, seed)
	seller = generator.random(60) < 0.4
	supply = np.where(seller, generator.uniform(1, 50, 60), 0.0)
	demand = np.where(seller, 0.0, generator.uniform(0, 30, 60))
	capacity = generator.uniform(2, 60, 60)
	outcome = LocalFirstPass(network, capacity).run(supply, demand)
	sold, served = supply * outcome.sold_share, demand * outcome.served_share

	assert sold.sum() == pytest.approx(served.sum())
	assert sold.sum() == pytest.approx(outcome.total_matched())
	assert np.all(sold <= supply + 1e-9) and np.all(served <= demand + 1e-9)
	up, down = outcome.edge_flows_up_and_down()
	assert np.all(up <= capacity + 1e-9) and np.all(down <= capacity + 1e-9)


def test_edge_flows_count_only_energy_that_was_really_sold_not_everything_that_was_offered_up():
	# Y offers 10 and sells 7: X takes 3 and the root takes 4, so 7 crossed the cable above Y and 4 the cable above X
	_, _, surplus = run([-1, 0, 1], [0, 0, 10], [4, 3, 0])
	up, _ = surplus.edge_flows_up_and_down()

	assert up.tolist() == pytest.approx([0.0, 4.0, 7.0])
	# the buyer two cables down wants 5, the root has only 2: only 2 came down the two cables
	_, _, deficit = run([-1, 0, 1], [2, 0, 0], [0, 0, 5])
	_, down = deficit.edge_flows_up_and_down()

	assert down.tolist() == pytest.approx([0.0, 2.0, 2.0])
