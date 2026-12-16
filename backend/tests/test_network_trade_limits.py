"""Checks that the matcher respects converter ratings, cable current and the voltage band."""

import numpy as np
import pytest

from backend.tests.trade_examples import star_matcher


def test_a_converter_rating_limits_what_a_house_can_sell_and_receive():
	# rated 20 W: a seller can put in at most 20 Wh, a lossless buyer can take at most 20 Wh
	result = star_matcher([1.0, 1.0], rated=20.0).match([100.0, 0.0], [0.0, 100.0])

	assert result.sent_watt_hours[0] <= 20.0 + 1e-9
	assert result.received_watt_hours[1] <= 20.0 + 1e-9


def test_a_cable_that_would_overload_cuts_the_trade_back_to_its_limit():
	# 5 m cables are 0.0688 ohm out and back and carry 22 A safe, which at 12 V is 264 W. The seller's
	# cable carries everything sent, so sent = 264 W. The buyer gets r with r + 0.0688 x (22^2 + (r/12)^2)
	# = 264, which is 209.69 Wh (r = 230.7 - 0.000478 r^2)
	matcher = star_matcher([5.0, 5.0], rated=1000.0)

	result = matcher.match([1000.0, 0.0], [0.0, 400.0])

	assert result.sent_watt_hours[0] == pytest.approx(264.0, rel=1e-6)
	assert result.received_watt_hours[1] == pytest.approx(209.69, abs=0.01)
	assert result.balance_error_watt_hours() == pytest.approx(0.0, abs=1e-6)


def test_a_request_well_inside_the_cable_limit_is_not_cut():
	result = star_matcher([5.0, 5.0], rated=1000.0).match([1000.0, 0.0], [0.0, 100.0])

	assert result.received_watt_hours[1] == pytest.approx(100.0)


def test_a_large_village_balances_and_is_quick():
	houses = 50_000
	generator = np.random.default_rng(3)
	matcher = star_matcher(list(generator.uniform(10.0, 80.0, houses)), bus=48.0)
	seller = generator.random(houses) < 0.4
	sellable = np.where(seller, generator.uniform(5.0, 40.0, houses), 0.0)
	wanted = np.where(seller, 0.0, generator.uniform(0.0, 20.0, houses))

	result = matcher.match(sellable, wanted)

	assert result.balance_error_watt_hours() == pytest.approx(0.0, abs=1e-6)
	assert result.received_watt_hours.sum() > 0


def test_a_buyers_converter_delivers_at_most_its_rating_times_its_efficiency():
	# the buyer's converter is rated 100 W at 0.9 efficiency, so it delivers at most 90 Wh however much
	# is wanted; the seller's converter is big enough not to matter
	matcher = star_matcher([0.001, 0.001], efficiency=0.9, rated=[1000.0, 100.0])

	result = matcher.match([500.0, 0.0], [0.0, 400.0])

	assert result.received_watt_hours[1] == pytest.approx(90.0, rel=1e-4)


def test_the_voltage_limit_can_cut_a_trade_before_the_current_limit_does():
	# a 5% swing on 12 V is 0.6 V; the seller's 0.0688 ohm cable reaches that at 8.72 A, so 104.65 W is sent
	matcher = star_matcher([5.0, 5.0], rated=1000.0, swing=0.05)

	result = matcher.match([1000.0, 0.0], [0.0, 400.0])

	assert result.sent_watt_hours[0] == pytest.approx(0.6 / 0.0688 * 12.0, rel=1e-5)
	assert result.balance_error_watt_hours() == pytest.approx(0.0, abs=1e-6)
