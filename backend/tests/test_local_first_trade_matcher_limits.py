"""Checks the limits on a local-first trade: cable room, converter ratings, huge losses and speed."""

import time

import numpy as np
import pytest

from backend.tests.local_trade_examples import NEAR, matcher_for, zeros


def test_a_weak_far_cable_cuts_only_the_trade_that_uses_it():
	# 5% voltage swing: the 200 m cable to house 2 can carry little, but trades near the junction are untouched
	matcher = matcher_for([6, 6, 5, 6, 5, -1, 5], [5.0, 5.0, 200.0, 5.0, 20.0, 5.0], 5, swing=0.05)
	near_only = matcher.match([30, 0, 0, 0, 0], zeros(), [0, 0, 0, 20, 0])
	with_far = matcher.match([30, 0, 200, 0, 0], zeros(), [0, 0, 0, 100, 0])
	room_on_far_cable = matcher._capacity[2]

	assert near_only.received_watt_hours[3] == pytest.approx(20.0, abs=0.01)
	assert with_far.solar.sent_watt_hours[2] <= room_on_far_cable + 1e-9
	assert with_far.solar.sent_watt_hours[0] == pytest.approx(30.0)
	assert with_far.balance_error_watt_hours() == pytest.approx(0.0, abs=1e-9)


def test_a_village_of_fifty_thousand_houses_is_matched_in_a_fraction_of_a_second():
	count = 50_000
	generator = np.random.default_rng(1)
	parents = np.concatenate([np.arange(1, count + 1) // 2 - 1, [-1]])
	parents[0] = count  # house 0 hangs off the root junction
	lengths = generator.uniform(5.0, 30.0, count)
	matcher = matcher_for(parents, lengths, count)
	seller = generator.random(count) < 0.4
	solar = np.where(seller, 20.0, 0.0)
	wanted = np.where(seller, 0.0, 10.0)
	started = time.perf_counter()
	result = matcher.match(solar, np.zeros(count), wanted)
	seconds = time.perf_counter() - started

	assert result.total_traded_watt_hours() > 0.0
	assert seconds < 2.0


def test_a_buyers_own_converter_rating_limits_what_it_receives():
	# the seller's converter takes 500 W, the buyer's only 10 W
	matcher = matcher_for([2, 2, -1], [NEAR, NEAR], 2, rated=[500.0, 10.0])
	result = matcher.match([100, 0], [0, 0], [0, 50])

	assert result.received_watt_hours[1] == pytest.approx(10.0, rel=1e-6)


def test_battery_energy_may_only_use_the_cable_room_the_solar_energy_left():
	# one seller with solar and battery energy, one buyer on a cable that is nearly full: together the two tiers
	# stay inside the cable limit, so the battery tier gets only what is left
	matcher = matcher_for([2, 2, -1], [5.0, 400.0], 2, swing=0.05)
	room = matcher._capacity[1]
	result = matcher.match([100, 0], [100, 0], [0, 500])
	sent_to_cable = (
		result.solar.sent_for_buyers_watt_hours[1] + result.storage.sent_for_buyers_watt_hours[1]
	)

	assert result.solar.received_watt_hours[1] > 0.0
	assert sent_to_cable <= room * (1 + 1e-6)
	assert result.balance_error_watt_hours() == pytest.approx(0.0, abs=1e-9)


def test_a_cable_that_would_lose_nearly_everything_gives_a_small_finite_trade():
	# 2000 m of 2.5 mm2 at 12 V on both sides: the loop resistance is so large that nearly all of what is sent
	# is lost on the way, which the loss cap must handle without dividing by zero
	matcher = matcher_for([2, 2, -1], [2000.0, 2000.0], 2)
	result = matcher.match([100, 0], [0, 0], [0, 5])

	assert np.isfinite(result.received_watt_hours).all()
	assert 0.0 <= result.received_watt_hours[1] <= 5.0
	assert result.balance_error_watt_hours() == pytest.approx(0.0, abs=1e-9)


def test_buyers_are_charged_for_the_energy_the_sellers_sent_even_when_converters_lose_some():
	matcher = matcher_for([3, 3, 3, -1], [NEAR, NEAR, NEAR], 3, efficiency=0.9)
	result = matcher.match([100, 0, 0], [0, 0, 0], [0, 20, 40])
	charged = result.solar.sent_for_buyers_watt_hours

	assert charged.sum() == pytest.approx(result.solar.sent_watt_hours.sum())
	assert charged[2] == pytest.approx(2 * charged[1], rel=1e-6)
