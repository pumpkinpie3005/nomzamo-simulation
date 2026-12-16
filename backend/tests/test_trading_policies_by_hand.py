"""Checks the three trading policies on the reference battery (50 Wh stored, 20 Wh floor, 90% efficient)."""

import pytest

from backend.app.engine.seller_guarantee_policy import SellerGuaranteePolicy
from backend.app.engine.surplus_only_policy import SurplusOnlyPolicy
from backend.app.engine.trading_policy import TradingPolicy
from backend.app.engine.unrestricted_policy import UnrestrictedPolicy
from backend.tests.reference_equipment import reference_battery


def sellable(policy, spare, shadow_stored, own_discharge=0.0):
	# one house, one hour
	return policy.sellable_watt_hours(
		[spare], [own_discharge], reference_battery(), [shadow_stored]
	).tolist()


def test_the_interface_cannot_be_used_directly():
	with pytest.raises(TypeError):
		TradingPolicy()


def test_surplus_only_sells_the_spare_solar_and_nothing_else():
	assert sellable(SurplusOnlyPolicy(), 30.0, 70.0) == [30.0]


def test_unrestricted_adds_the_battery_down_to_its_minimum():
	# 30 spare + (50 - 20 floor) x 0.9 = 57
	assert sellable(UnrestrictedPolicy(), 30.0, 70.0) == pytest.approx([57.0])


def test_the_guarantee_keeps_solar_to_catch_up_with_a_fuller_shadow_battery():
	# the shadow holds 70 Wh and the real battery 50 Wh: catching up takes 20 / 0.9 = 22.22 Wh of the
	# 30 Wh spare, so 7.78 Wh is for sale and nothing comes from the battery
	assert sellable(SellerGuaranteePolicy(), 30.0, 70.0) == pytest.approx([30.0 - 20.0 / 0.9])


def test_the_guarantee_sells_storage_above_the_shadow_level_too():
	# shadow at 30 Wh: all 30 spare, plus (50 - 30) x 0.9 = 18 Wh from the battery
	assert sellable(SellerGuaranteePolicy(), 30.0, 30.0) == pytest.approx([48.0])


def test_the_guarantee_never_sells_below_the_minimum_charge_even_if_the_shadow_is_lower():
	# shadow at 5 Wh is under the 20 Wh floor, so only (50 - 20) x 0.9 = 27 Wh can come from storage
	assert sellable(SellerGuaranteePolicy(), 0.0, 5.0) == pytest.approx([27.0])


def test_the_guarantee_sells_nothing_when_the_battery_is_behind_and_there_is_no_spare_solar():
	assert sellable(SellerGuaranteePolicy(), 0.0, 70.0) == [0.0]


def test_power_the_battery_already_gave_to_the_house_reduces_what_it_can_sell():
	# 95 of the 100 W discharge limit is used, so only 5 Wh more can be given
	assert sellable(UnrestrictedPolicy(), 0.0, 0.0, own_discharge=95.0) == pytest.approx([5.0])


def test_the_guarantee_also_respects_the_discharge_power_already_used():
	# 27 Wh is above the floor but 95 of the 100 W limit is gone, so only 5 Wh can be given
	assert sellable(SellerGuaranteePolicy(), 0.0, 5.0, own_discharge=95.0) == pytest.approx([5.0])
