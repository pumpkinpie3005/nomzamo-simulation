"""Plays whole hours with random sales and checks the seller guarantee holds for every house and hour."""

import numpy as np

from backend.app.engine.pv_fleet import PvFleet
from backend.app.engine.seller_guarantee_policy import SellerGuaranteePolicy
from backend.app.engine.standalone_shadow_fleet import StandaloneShadowFleet
from backend.app.engine.unrestricted_policy import UnrestrictedPolicy
from backend.tests.reference_equipment import reference_battery

HOUSES = 40
HOURS = 48


def play(policy, seed):
	# each hour: shadow steps, the real house serves its own load, offers what the policy allows, sells a
	# random share of it (solar first, then battery) and charges with the solar it did not sell
	generator = np.random.default_rng(seed)
	pv = PvFleet(generator.uniform(10.0, 120.0, HOUSES))
	battery = reference_battery(capacity_watt_hours=generator.uniform(40.0, 200.0, HOUSES))
	shadow = StandaloneShadowFleet(pv, battery)
	worst_shortfall = 0.0
	for hour in range(HOURS):
		sun = np.clip(np.sin(np.pi * (hour % 24 - 6) / 12), 0.0, None) * np.ones(HOUSES)
		demand = generator.uniform(0.0, 40.0, HOUSES)
		shadow.step(demand, sun)
		pv_wh = pv.output_for(sun)
		direct = np.minimum(pv_wh, demand)
		own_discharge = battery.discharge(demand - direct)
		spare = pv_wh - direct
		offered = policy.sellable_watt_hours(
			spare, own_discharge, battery, shadow.stored_watt_hours
		)
		sold = offered * generator.uniform(0.0, 1.0, HOUSES)
		sold_solar = np.minimum(sold, spare)
		delivered = battery.discharge(sold - sold_solar)
		assert np.allclose(
			delivered, sold - sold_solar
		)  # the policy never offers what cannot be given
		battery.charge(spare - sold_solar)
		worst_shortfall = max(
			worst_shortfall, (shadow.stored_watt_hours - battery.stored_watt_hours).max()
		)

	return worst_shortfall


def test_with_the_guarantee_no_battery_ever_ends_an_hour_below_its_shadow():
	for seed in range(5):
		assert play(SellerGuaranteePolicy(), seed) < 1e-9


def test_without_the_guarantee_batteries_do_fall_below_their_shadow():
	# this proves the test above could have failed
	assert play(UnrestrictedPolicy(), 0) > 1.0
