"""Checks that a study of a large village finishes quickly and still balances."""

import time

import numpy as np
import pytest

from backend.app.engine.community_study import CommunityStudy
from backend.app.engine.pv_fleet import PvFleet
from backend.app.engine.seller_guarantee_policy import SellerGuaranteePolicy
from backend.app.engine.settlement_calculator import SettlementCalculator
from backend.tests.local_trade_examples import matcher_for
from backend.tests.reference_equipment import reference_battery
from backend.tests.trading_hour_examples import TARIFFS


def large_village_study(house_count, efficiency=1.0):
	# a binary tree of cables, with short runs so voltage drop is small; houses differ in panel size
	generator = np.random.default_rng(3)
	parents = np.concatenate([np.arange(1, house_count + 1) // 2 - 1, [-1]])
	parents[0] = house_count
	matcher = matcher_for(
		parents, generator.uniform(5.0, 20.0, house_count), house_count, swing=0.2
	)
	panels = generator.choice([20.0, 100.0, 200.0], house_count)
	battery = reference_battery(capacity_watt_hours=np.full(house_count, 100.0))

	return CommunityStudy(
		PvFleet(panels), battery, matcher, SettlementCalculator(TARIFFS), SellerGuaranteePolicy()
	)


def test_two_thousand_houses_for_two_days_run_in_seconds_and_balance():
	count, hours = 2000, 48
	generator = np.random.default_rng(4)
	hour_of_day = np.arange(hours) % 24
	sun = np.clip(np.sin((hour_of_day - 6) / 12 * np.pi), 0, None)[:, None] * np.ones((1, count))
	demand = generator.uniform(0.0, 40.0, (hours, count))
	started = time.perf_counter()
	result = large_village_study(count).run(
		demand, sun, np.full(count, 50.0), recorded_house_indices=[0, 1]
	)
	seconds = time.perf_counter() - started

	assert result.totals.sent_watt_hours.sum() > 0.0
	assert result.totals.balance_error_watt_hours() == pytest.approx(0.0, abs=1e-3)
	assert result.unmet_demand_saved_watt_hours() >= 0.0
	assert seconds < 20.0


def test_converters_that_lose_energy_never_leave_a_hair_of_negative_unsold_sun():
	# rounding in the converter maths once made a seller send a billionth of a watt-hour more than its spare sun,
	# which crashed the battery charge; found by the 10,000 house benchmark
	count, hours = 300, 48
	generator = np.random.default_rng(5)
	hour_of_day = np.arange(hours) % 24
	sun = np.clip(np.sin((hour_of_day - 6) / 12 * np.pi), 0, None)[:, None] * np.ones((1, count))
	demand = generator.uniform(0.0, 40.0, (hours, count))
	result = large_village_study(count, efficiency=0.9).run(demand, sun, np.full(count, 50.0))

	assert result.totals.sent_watt_hours.sum() > 0.0
	assert result.totals.balance_error_watt_hours() == pytest.approx(0.0, abs=1e-3)
