"""Checks one networked hour by hand on a two-house village: house 0 has the sun, house 1 has none."""

import pytest

from backend.app.engine.seller_guarantee_policy import SellerGuaranteePolicy
from backend.app.engine.surplus_only_policy import SurplusOnlyPolicy
from backend.app.engine.unrestricted_policy import UnrestrictedPolicy
from backend.tests.trading_hour_examples import TwoHouseVillage


def test_a_house_with_sun_serves_a_house_without_it():
	# house 0: 80 Wh of sun, no load. house 1: no sun, 60 Wh load; its battery gives 27, so 33 Wh is bought
	village = TwoHouseVillage(SurplusOnlyPolicy())
	values = village.run_hour([0.0, 60.0], 0.8)

	assert values["energy_bought_watt_hours"][1] == pytest.approx(33.0, abs=1e-3)
	assert values["energy_sold_watt_hours"][0] == pytest.approx(33.0, abs=1e-3)
	assert values["unmet_demand_watt_hours"][1] == pytest.approx(0.0, abs=1e-3)
	assert values["demand_served_watt_hours"][1] == pytest.approx(60.0, abs=1e-3)


def test_unsold_sun_charges_the_sellers_battery():
	# 80 Wh spare, 33 sold, 47 offered to a battery that takes at most 50 Wh in an hour
	values = TwoHouseVillage(SurplusOnlyPolicy()).run_hour([0.0, 60.0], 0.8)

	assert values["charge_watt_hours"][0] == pytest.approx(47.0, abs=1e-3)
	assert values["curtailment_watt_hours"][0] == pytest.approx(0.0, abs=1e-3)


def test_the_money_moves_between_the_wallets():
	# the buyer pays 33 Wh x R0.002 + 33 Wh x R0.0005 = R0.0825; the seller earns 33 x R0.002 = R0.066
	village = TwoHouseVillage(SurplusOnlyPolicy())
	village.run_hour([0.0, 60.0], 0.8)

	assert village.wallets.balances_rand.tolist() == pytest.approx([10.066, 9.9175], abs=1e-4)
	assert village.totals.net_bill_rand.tolist() == pytest.approx([-0.066, 0.0825], abs=1e-4)


def test_with_nothing_to_sell_the_hour_matches_the_houses_standing_alone():
	village = TwoHouseVillage(SurplusOnlyPolicy())
	values = village.run_hour([5.0, 60.0], 0.0)

	assert values["energy_bought_watt_hours"].tolist() == [0.0, 0.0]
	assert values["unmet_demand_watt_hours"].tolist() == pytest.approx(
		village.shadow.unmet_watt_hours.tolist()
	)
	assert village.totals.net_bill_rand.tolist() == [0.0, 0.0]


def test_a_house_that_is_short_does_not_sell():
	# both houses have a big load and little sun: nobody has spare energy, so nobody trades
	village = TwoHouseVillage(SurplusOnlyPolicy(), panels=(100.0, 100.0))
	values = village.run_hour([90.0, 90.0], 0.5)

	assert values["energy_sold_watt_hours"].tolist() == [0.0, 0.0]


def test_the_seller_guarantee_keeps_a_seller_battery_up_to_its_twin():
	# a seller whose battery is behind the twin may not sell stored energy, even with a buyer waiting
	village = TwoHouseVillage(SellerGuaranteePolicy())
	for _ in range(3):
		village.run_hour([0.0, 60.0], 0.0)
		assert (village.battery.stored_watt_hours >= village.shadow.stored_watt_hours - 1e-9).all()


def test_a_buyer_with_an_empty_wallet_stays_unserved():
	village = TwoHouseVillage(SurplusOnlyPolicy(), wallet_rand=0.0)
	values = village.run_hour([0.0, 60.0], 0.8)

	assert values["energy_bought_watt_hours"].tolist() == [0.0, 0.0]
	assert values["unmet_demand_watt_hours"][1] == pytest.approx(33.0)


def test_battery_energy_can_be_sold_at_the_non_solar_price_and_leaves_the_sellers_battery():
	# no sun anywhere; house 0's battery (50 Wh, 20 Wh minimum) can give 27 Wh, house 1 wants 33 more than its own 27
	village = TwoHouseVillage(UnrestrictedPolicy())
	values = village.run_hour([0.0, 60.0], 0.0)

	assert values["energy_sold_watt_hours"][0] == pytest.approx(27.0, abs=1e-3)
	assert values["discharge_watt_hours"][0] == pytest.approx(27.0, abs=1e-3)
	assert village.battery.stored_watt_hours[0] == pytest.approx(20.0, abs=1e-3)
	assert village.totals.net_bill_rand[1] == pytest.approx(27 * 0.003 + 27 * 0.0005, abs=1e-4)


def test_sun_is_sold_before_battery_energy_and_both_can_be_sold_in_one_hour():
	# house 0: 20 Wh of sun and 27 Wh deliverable from its battery; house 1 wants far more than that
	village = TwoHouseVillage(UnrestrictedPolicy())
	values = village.run_hour([0.0, 100.0], 0.2)

	assert values["energy_sold_watt_hours"][0] == pytest.approx(47.0, abs=1e-3)
	assert values["discharge_watt_hours"][0] == pytest.approx(27.0, abs=1e-3)
	assert values["charge_watt_hours"][0] == pytest.approx(0.0, abs=1e-3)
