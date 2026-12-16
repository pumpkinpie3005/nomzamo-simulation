"""Checks the matcher on random trees, with the full flow solver as an independent referee."""

import numpy as np
import pytest

from backend.app.engine.converter_model import ConverterModel
from backend.app.engine.network_trade_matcher import NetworkTradeMatcher
from backend.app.engine.radial_flow_solver import RadialFlowSolver
from backend.tests.flow_examples import random_network

BUS = 48.0


def random_hour(node_count, seed, size=1.0):
	# some houses sell, the rest buy; a different random mix every seed, scaled by size
	generator = np.random.default_rng(seed)
	seller = generator.random(node_count) < 0.4
	sellable = np.where(seller, generator.uniform(5.0, 60.0, node_count), 0.0) * size
	wanted = np.where(seller, 0.0, generator.uniform(0.0, 40.0, node_count)) * size

	return sellable, wanted


@pytest.mark.parametrize("seed", range(6))
def test_the_full_solver_agrees_the_network_balances_with_nobody_supplying_the_gap(seed):
	# the root of the full solver is the slack: if the matcher's energy balance is right, the slack is ~0
	network = random_network(40, seed)
	converters = ConverterModel(0.9, 0.0, 500.0)
	result = NetworkTradeMatcher(network, converters, BUS).match(*random_hour(40, seed))
	bus_power = result.sent_watt_hours * 0.9 - result.received_watt_hours / 0.9
	solved = RadialFlowSolver(network, BUS).solve(bus_power)

	# the root is also a house, so the slack supplies exactly that house's own bus power and nothing else
	assert result.balance_error_watt_hours() == pytest.approx(0.0, abs=1e-6)
	assert solved.converged.all()
	gap = solved.root_injection_watts()[0] - bus_power[network.root]
	assert abs(gap) < 0.01 * result.received_watt_hours.sum()


@pytest.mark.parametrize("seed", range(6))
def test_no_cable_is_loaded_past_its_safe_current_by_the_full_solver_either(seed):
	# big offers and requests (up to 20 times larger) so that the cable limits really bind
	network = random_network(40, seed)
	converters = ConverterModel(0.9, 0.0, 5000.0)
	result = NetworkTradeMatcher(network, converters, BUS).match(*random_hour(40, seed + 50, 20.0))
	bus_power = result.sent_watt_hours * 0.9 - result.received_watt_hours / 0.9
	solved = RadialFlowSolver(network, BUS).solve(bus_power)
	loading = network.segments.loading_fraction(solved.segment_currents)

	assert result.received_watt_hours.sum() > 0
	assert loading.max() < 1.05  # the matcher ignores voltage sag, so a few percent is allowed


def test_every_seller_sends_the_same_share_of_what_it_offers():
	network = random_network(40, 9)
	sellable, wanted = random_hour(40, 9)
	result = NetworkTradeMatcher(network, ConverterModel(1.0, 0.0, 500.0), BUS).match(
		sellable, wanted
	)
	selling = sellable > 0
	shares = result.sent_watt_hours[selling] / sellable[selling]

	assert np.allclose(shares, shares[0])
