"""Checks the pooled network numbers on small layouts worked by hand (2.5 mm2 copper: 1.376 ohm loop per 100 m)."""

import numpy as np
import pytest

from backend.app.engine.converter_model import ConverterModel
from backend.app.engine.pooled_network import PooledNetwork
from backend.app.engine.pooled_network_estimator import PooledNetworkEstimator
from backend.tests.flow_examples import network_with_lengths

BUS = 12.0


def estimator(trade=10.0, swing=0.05):
	return PooledNetworkEstimator(
		BUS, typical_trade_watt_hours=trade, max_voltage_swing_fraction=swing
	)


def test_a_star_of_three_100_m_cables_loses_19_percent_on_a_typical_trade_and_converters_cost_the_rest():
	# every pair of houses is joined by two cables: 2 x 1.376 = 2.752 ohm; loss = 10 x 2.752 / 144 = 0.19111
	star = network_with_lengths([3, 3, 3, -1], [100.0] * 3, 3)
	pooled = estimator().estimate(star, ConverterModel(0.9, 0.0, 500.0))

	assert pooled.efficiency == pytest.approx(0.81 * (1 - 0.191111), abs=1e-5)


def test_a_chain_averages_its_pairs_by_how_many_each_cable_separates():
	# houses 0-1-2 in a line with 100 m between neighbours: pair resistances 1.376, 1.376 and 2.752, mean 1.8347 ohm
	chain = network_with_lengths([-1, 0, 1], [100.0, 100.0], 3)
	pooled = estimator().estimate(chain, ConverterModel(1.0, 0.0, 500.0))

	assert pooled.efficiency == pytest.approx(1 - 10 * 1.834667 / 144, abs=1e-5)


def test_the_transfer_limit_is_the_room_on_the_cables_leaving_the_root():
	# each 100 m cable carries 12 V x min(22 A, 0.05 x 12 V / 1.376 ohm = 0.436 A) x 1 h x 0.98 = 5.128 Wh
	star = network_with_lengths([3, 3, 3, -1], [100.0] * 3, 3)
	pooled = estimator().estimate(star, ConverterModel(1.0, 0.0, 500.0))

	assert pooled.transfer_limit_watt_hours == pytest.approx(
		3 * 12 * (0.05 * 12 / 1.376) * 0.98, rel=1e-4
	)


def test_shorter_cables_waste_less_and_carry_more():
	long = network_with_lengths([3, 3, 3, -1], [100.0] * 3, 3)
	short = network_with_lengths([3, 3, 3, -1], [10.0] * 3, 3)
	converters = ConverterModel(1.0, 0.0, 500.0)

	assert (
		estimator().estimate(short, converters).efficiency
		> estimator().estimate(long, converters).efficiency
	)
	assert (
		estimator().estimate(short, converters).transfer_limit_watt_hours
		> estimator().estimate(long, converters).transfer_limit_watt_hours
	)


def test_a_bigger_typical_trade_means_a_bigger_loss():
	star = network_with_lengths([3, 3, 3, -1], [100.0] * 3, 3)
	converters = ConverterModel(1.0, 0.0, 500.0)

	assert (
		estimator(trade=20.0).estimate(star, converters).efficiency
		< estimator(trade=5.0).estimate(star, converters).efficiency
	)


def test_a_single_house_has_no_path_loss():
	one = network_with_lengths([1, -1], [100.0], 1)

	assert estimator().estimate(one, ConverterModel(1.0, 0.0, 500.0)).efficiency == 1.0


def test_a_hopelessly_long_path_still_gives_a_positive_efficiency():
	star = network_with_lengths([3, 3, 3, -1], [1e6] * 3, 3)

	assert estimator().estimate(star, ConverterModel(1.0, 0.0, 500.0)).efficiency > 0.0


def test_the_pooled_network_refuses_nonsense():
	with pytest.raises(ValueError, match="above 0"):
		PooledNetwork(0.0, 10.0)

	with pytest.raises(ValueError, match="at most 1"):
		PooledNetwork(1.5, 10.0)

	with pytest.raises(ValueError, match="negative"):
		PooledNetwork(0.9, -1.0)

	assert np.isclose(PooledNetwork(0.9, 0.0).transfer_limit_watt_hours, 0.0)


def test_a_junction_inside_the_layout_is_not_counted_as_a_house_and_only_the_root_cable_limits_transfer():
	# houses 0 and 1 hang off junction 2, which hangs off the root junction 3, all on 100 m cables:
	# the only pair is 0-1 over two cables (2.752 ohm), and the single cable leaving the root has the deepest path
	# below it of 2 x 1.376 ohm, so it carries 12 V x (0.05 x 12 V / 2.752 ohm) x 0.98 Wh
	layout = network_with_lengths([2, 2, 3, -1], [100.0] * 3, 2)
	pooled = estimator().estimate(layout, ConverterModel(1.0, 0.0, 500.0))

	assert pooled.efficiency == pytest.approx(1 - 10 * 2.752 / 144, abs=1e-5)
	assert pooled.transfer_limit_watt_hours == pytest.approx(
		12 * (0.05 * 12 / 2.752) * 0.98, rel=1e-4
	)
