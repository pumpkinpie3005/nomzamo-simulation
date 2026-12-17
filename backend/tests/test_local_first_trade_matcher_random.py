"""Checks the local-first matcher on random trees, with the full flow solver as an independent referee."""

import numpy as np
import pytest

from backend.app.engine.converter_model import ConverterModel
from backend.app.engine.local_first_trade_matcher import LocalFirstTradeMatcher
from backend.app.engine.radial_flow_solver import RadialFlowSolver
from backend.tests.flow_examples import random_network

BUS = 48.0


def random_hour(node_count, seed, size=1.0):
	# some houses sell (solar, or battery too), the rest buy; a different random mix every seed, scaled by size
	generator = np.random.default_rng(seed)
	seller = generator.random(node_count) < 0.4
	solar = np.where(seller, generator.uniform(5.0, 60.0, node_count), 0.0) * size
	storage = np.where(seller, generator.uniform(0.0, 30.0, node_count), 0.0) * size
	wanted = np.where(seller, 0.0, generator.uniform(0.0, 40.0, node_count)) * size

	return solar, storage, wanted


def matched_hour(seed, size=1.0, rated=500.0, efficiency=0.9):
	# a random 40-house tree, one hour of trading, and the bus power each house put on the network
	network = random_network(40, seed)
	matcher = LocalFirstTradeMatcher(network, ConverterModel(efficiency, 0.0, rated), BUS)
	result = matcher.match(*random_hour(40, seed + 50, size))
	bus_power = result.sent_watt_hours * efficiency - result.received_watt_hours / efficiency

	return network, result, bus_power


@pytest.mark.parametrize("seed", range(6))
def test_energy_balances_exactly_in_every_random_hour(seed):
	_, result, _ = matched_hour(seed)

	assert result.total_traded_watt_hours() > 0
	assert result.balance_error_watt_hours() == pytest.approx(0.0, abs=1e-6)


@pytest.mark.parametrize("seed", range(6))
def test_the_full_solver_agrees_nobody_outside_the_village_supplies_the_gap(seed):
	# the root of the full solver is the slack: it supplies only the root house's own bus power
	network, result, bus_power = matched_hour(seed)
	solved = RadialFlowSolver(network, BUS).solve(bus_power)
	gap = solved.root_injection_watts()[0] - bus_power[network.root]

	assert solved.converged.all()
	assert abs(gap) < 0.05 * result.received_watt_hours.sum()


@pytest.mark.parametrize("seed", range(6))
def test_no_cable_is_loaded_past_its_safe_current_by_the_full_solver_either(seed):
	# big offers and requests (20 times larger) so that the cable limits really bind
	network, _, bus_power = matched_hour(seed, size=20.0, rated=5000.0)
	loading = network.segments.loading_fraction(
		RadialFlowSolver(network, BUS).solve(bus_power).segment_currents
	)

	assert (
		loading.max() < 1.05
	)  # the matcher works to a first-order loss, so a few percent is allowed


@pytest.mark.parametrize("seed", range(6))
def test_nobody_receives_more_than_wanted_or_sends_more_than_offered(seed):
	_, result, _ = matched_hour(seed, size=3.0)
	solar, storage, wanted = random_hour(40, seed + 50, 3.0)

	assert np.all(result.received_watt_hours <= wanted + 1e-9)
	assert np.all(result.solar.sent_watt_hours <= solar + 1e-9)
	assert np.all(result.storage.sent_watt_hours <= storage + 1e-9)
