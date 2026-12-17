"""Checks the whole study on the two-house village: house 0 has the sun, house 1 has none."""

import numpy as np
import pytest

from backend.app.engine.community_study import CommunityStudy
from backend.app.engine.harm_checker import HarmChecker
from backend.app.engine.hour_chunker import HourChunker
from backend.app.engine.hourly_dispatch_engine import HourlyDispatchEngine
from backend.app.engine.pv_fleet import PvFleet
from backend.app.engine.seller_guarantee_policy import SellerGuaranteePolicy
from backend.app.engine.settlement_calculator import SettlementCalculator
from backend.app.engine.surplus_only_policy import SurplusOnlyPolicy
from backend.tests.local_trade_examples import NEAR, matcher_for
from backend.tests.reference_equipment import reference_battery
from backend.tests.trading_hour_examples import TARIFFS

PANELS = np.array([100.0, 1e-9])
DEMAND = np.array([[0.0, 60.0], [0.0, 60.0], [5.0, 60.0], [5.0, 20.0]])
SUN = np.array([[0.8, 0.8], [0.6, 0.6], [0.0, 0.0], [0.0, 0.0]])
WALLETS = [10.0, 10.0]


def study(policy=None):
	# the matcher joins two houses through a hub on very short cables
	battery = reference_battery(capacity_watt_hours=[100.0, 100.0])
	matcher = matcher_for([2, 2, -1], [NEAR, NEAR], 2)

	return CommunityStudy(
		PvFleet(PANELS),
		battery,
		matcher,
		SettlementCalculator(TARIFFS),
		policy or SurplusOnlyPolicy(),
	)


def test_the_village_serves_more_demand_than_two_houses_standing_alone():
	result = study().run(DEMAND, SUN, WALLETS)

	assert result.unmet_watt_hours.sum() < result.standalone_unmet_watt_hours.sum()
	assert result.unmet_demand_saved_watt_hours() > 0.0


def test_the_standalone_twin_matches_the_independent_engine_run():
	alone = HourlyDispatchEngine().run(
		PvFleet(PANELS), reference_battery(capacity_watt_hours=[100.0, 100.0]), DEMAND, SUN
	)
	result = study().run(DEMAND, SUN, WALLETS)

	assert result.standalone_unmet_watt_hours.tolist() == pytest.approx(
		alone.total_watt_hours("unmet_demand_watt_hours").tolist()
	)


def test_energy_balances_over_the_whole_run():
	result = study().run(DEMAND, SUN, WALLETS)

	assert result.totals.balance_error_watt_hours() == pytest.approx(0.0, abs=1e-6)
	assert result.totals.sent_watt_hours.sum() > 0.0


def test_the_buyer_pays_but_is_served_better_so_nobody_is_flagged():
	report = study().run(DEMAND, SUN, WALLETS).harm_report()

	assert report.worse_on_money.tolist() == [False, False]
	assert report.worse_on_service.tolist() == [False, False]
	assert report.no_house_worse_off()


def test_a_buyer_who_pays_and_gets_no_better_service_is_flagged_on_money():
	# an empty wallet means nothing is bought, but a tiny net bill with no service gain is still harm
	result = study().run(DEMAND, SUN, WALLETS)
	checker_report = HarmChecker().check(
		[0.0, 0.5], result.unmet_watt_hours, result.unmet_watt_hours
	)

	assert checker_report.worse_on_money.tolist() == [False, True]


def test_the_seller_guarantee_never_leaves_a_seller_with_more_unmet_demand_than_alone():
	result = study(SellerGuaranteePolicy()).run(DEMAND, SUN, WALLETS)

	assert not result.harm_report().worse_on_service.any()


def test_the_network_keeps_only_the_fee_and_the_wallets_balance_it():
	result = study().run(DEMAND, SUN, WALLETS)
	spent = 20.0 - result.wallets.balances_rand.sum()

	assert spent == pytest.approx(result.totals.network_income_rand(), abs=1e-9)


def test_hourly_detail_is_recorded_for_the_chosen_houses_only():
	result = study().run(DEMAND, SUN, WALLETS, recorded_house_indices=[1])

	assert result.dispatch.hourly("energy_bought_watt_hours").shape == (4, 1)
	assert result.dispatch.total_watt_hours("energy_bought_watt_hours").shape == (2,)


def test_running_twice_gives_the_same_answer_and_leaves_the_equipment_alone():
	the_study = study()
	first = the_study.run(DEMAND, SUN, WALLETS)
	second = the_study.run(DEMAND, SUN, WALLETS)

	assert first.unmet_watt_hours.tolist() == second.unmet_watt_hours.tolist()
	assert first.totals.net_bill_rand.tolist() == second.totals.net_bill_rand.tolist()


@pytest.mark.parametrize(
	"demand, sun, message",
	[
		(np.zeros((3, 2)), np.zeros((4, 2)), "both be"),
		(np.zeros((3, 3)), np.zeros((3, 3)), "both be"),
		(np.zeros(4), np.zeros(4), "both be"),
		(-np.ones((3, 2)), np.zeros((3, 2)), "negative"),
	],
)
def test_misshapen_or_negative_inputs_are_refused(demand, sun, message):
	with pytest.raises(ValueError, match=message):
		study().run(demand, sun, WALLETS)


def test_the_record_holds_every_hour_of_demand():
	result = study().run(DEMAND, SUN, WALLETS)

	assert (
		result.dispatch.total_watt_hours("demand_watt_hours").tolist()
		== DEMAND.sum(axis=0).tolist()
	)


def test_a_policy_that_offers_energy_the_battery_does_not_have_is_caught_by_the_balance_check():
	class GreedyPolicy(SurplusOnlyPolicy):
		def sellable_watt_hours(self, spare, own_discharge, battery_fleet, shadow_stored):
			# offers 400 Wh of battery energy that does not exist
			return np.asarray(spare, dtype=float) + 400.0

	with pytest.raises(ValueError, match="Energy balance broken"):
		study(GreedyPolicy()).run(np.array([[0.0, 500.0]]), np.zeros((1, 2)), WALLETS)


def test_a_checker_with_wide_tolerances_can_be_given_to_the_report():
	result = study().run(DEMAND, SUN, WALLETS)
	relaxed = HarmChecker(money_tolerance_rand=100.0, service_tolerance_watt_hours=1e6)

	assert result.harm_report(relaxed).no_house_worse_off()


def test_a_run_in_chunks_gives_exactly_the_same_answer_as_one_run():
	whole = study().run(DEMAND, SUN, WALLETS)
	pieces = study().run_in_chunks(HourChunker(3).split(DEMAND, SUN), 4, WALLETS)

	assert pieces.unmet_watt_hours.tolist() == whole.unmet_watt_hours.tolist()
	assert pieces.totals.net_bill_rand.tolist() == whole.totals.net_bill_rand.tolist()
	assert pieces.wallets.balances_rand.tolist() == whole.wallets.balances_rand.tolist()
	hourly = "state_of_charge_fraction"
	assert pieces.dispatch.hourly(hourly).tolist() == whole.dispatch.hourly(hourly).tolist()


def test_chunks_that_do_not_add_up_to_the_expected_hours_are_refused():
	with pytest.raises(ValueError, match="expected"):
		study().run_in_chunks(HourChunker(2).split(DEMAND, SUN), 5, WALLETS)
