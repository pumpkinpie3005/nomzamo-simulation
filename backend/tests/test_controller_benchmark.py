"""Checks the benchmark on the two-house village: house 0 has the sun, house 1 has none."""

import numpy as np
import pytest

from backend.app.engine.community_study import CommunityStudy
from backend.app.engine.controller_benchmark import ControllerBenchmark
from backend.app.engine.converter_model import ConverterModel
from backend.app.engine.pv_fleet import PvFleet
from backend.app.engine.seller_guarantee_policy import SellerGuaranteePolicy
from backend.app.engine.settlement_calculator import SettlementCalculator
from backend.app.engine.surplus_only_policy import SurplusOnlyPolicy
from backend.app.engine.unrestricted_policy import UnrestrictedPolicy
from backend.tests.local_trade_examples import NEAR, matcher_for
from backend.tests.reference_equipment import reference_battery
from backend.tests.trading_hour_examples import TARIFFS

PANELS = np.array([100.0, 1e-9])
DEMAND = np.array([[0.0, 60.0], [0.0, 60.0], [5.0, 60.0], [5.0, 20.0]])
SUN = np.array([[0.8, 0.8], [0.6, 0.6], [0.0, 0.0], [0.0, 0.0]])


def benchmark(policy, max_houses=50, converter_efficiency=1.0, rated_watts=500.0):
	battery = reference_battery(capacity_watt_hours=[100.0, 100.0])
	study = CommunityStudy(
		PvFleet(PANELS),
		battery,
		matcher_for([2, 2, -1], [NEAR, NEAR], 2),
		SettlementCalculator(TARIFFS),
		policy,
	)

	return ControllerBenchmark(
		study,
		PvFleet(PANELS),
		battery,
		ConverterModel(converter_efficiency, 0.0, rated_watts),
		max_houses,
	)


def gap(policy, **kwargs):
	return benchmark(policy).gap(DEMAND, SUN, [10.0, 10.0], **kwargs)


def test_the_ideal_controller_is_never_worse_than_the_rules():
	for policy in (SurplusOnlyPolicy(), SellerGuaranteePolicy()):
		assert gap(policy).gap_watt_hours() >= -1e-6


def test_selling_only_spare_sun_leaves_demand_the_ideal_would_have_served():
	# the sun is gone in the last two hours and house 1 is short, but spare-sun-only never sells battery energy
	assert gap(SurplusOnlyPolicy()).gap_watt_hours() > 1.0


def test_protection_costs_something_selling_everything_is_closest_to_the_ideal():
	# measured on this village: unrestricted about 97%, spare sun only about 61%, seller guarantee about 55%;
	# the guarantee tops up the seller's own battery before selling, which the ideal controller does not need to do
	unrestricted = gap(UnrestrictedPolicy()).share_of_ideal_achieved()
	spare_only = gap(SurplusOnlyPolicy()).share_of_ideal_achieved()
	guarantee = gap(SellerGuaranteePolicy()).share_of_ideal_achieved()

	assert unrestricted > 0.9
	assert unrestricted > spare_only > 0.5
	assert unrestricted > guarantee > 0.5


def test_trading_helps_and_the_ideal_helps_at_least_as_much():
	result = gap(SellerGuaranteePolicy())

	assert result.improvement_achieved_watt_hours() > 0.0
	assert (
		result.improvement_possible_watt_hours() >= result.improvement_achieved_watt_hours() - 1e-6
	)


def test_the_nobody_worse_off_rule_can_cost_the_ideal_some_improvement():
	# both houses are short, only house 0 has sun: helping house 1 by the most possible leaves house 0 worse off
	demand = np.array([[40.0, 60.0]] * 4)
	sun = np.array([[0.8, 0.0]] * 2 + [[0.0, 0.0]] * 2)
	protected = benchmark(SurplusOnlyPolicy()).gap(demand, sun, [10.0, 10.0])
	free = benchmark(SurplusOnlyPolicy()).gap(demand, sun, [10.0, 10.0], nobody_worse_off=False)

	assert protected.improvement_possible_watt_hours() == pytest.approx(30.7778, abs=1e-3)
	assert free.improvement_possible_watt_hours() == pytest.approx(35.0, abs=1e-3)


def test_lossy_converters_shrink_what_the_ideal_can_share():
	# no sun, house 1 short: house 0's battery can give 27 Wh. Through two converters of 50% that is 27 x 0.25 = 6.75
	demand = np.array([[0.0, 60.0]] * 2)
	sun = np.zeros((2, 2))
	perfect = benchmark(SurplusOnlyPolicy()).gap(demand, sun, [10.0, 10.0], nobody_worse_off=False)
	lossy = benchmark(SurplusOnlyPolicy(), converter_efficiency=0.5).gap(
		demand, sun, [10.0, 10.0], nobody_worse_off=False
	)

	assert perfect.improvement_possible_watt_hours() == pytest.approx(27.0, abs=1e-4)
	assert lossy.improvement_possible_watt_hours() == pytest.approx(6.75, abs=1e-4)


def test_a_small_converter_rating_limits_what_the_ideal_can_share():
	# the same no-sun case, but each converter takes only 10 W for one hour, so at most 10 Wh moves
	demand = np.array([[0.0, 60.0]])
	rated = benchmark(SurplusOnlyPolicy(), rated_watts=10.0)
	result = rated.gap(demand, np.zeros((1, 2)), [10.0, 10.0], nobody_worse_off=False)

	assert result.improvement_possible_watt_hours() == pytest.approx(10.0, abs=1e-4)


def test_large_clusters_are_refused():
	with pytest.raises(ValueError, match="at most 1 houses"):
		benchmark(SurplusOnlyPolicy(), max_houses=1).gap(DEMAND, SUN, [10.0, 10.0])
