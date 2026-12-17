"""Checks the container that records a dispatch run and polices its energy balance."""

import numpy as np
import pytest

from backend.app.engine.dispatch_result import FLOW_SERIES, STATE_SERIES, DispatchResult


def balanced_hour(house_count):
	# every series zero except one balanced flow: 10 Wh of sun serves 10 Wh of demand
	values = {name: np.zeros(house_count) for name in FLOW_SERIES + STATE_SERIES}
	values["pv_generation_watt_hours"][:] = 10.0
	values["demand_watt_hours"][:] = 10.0
	values["demand_served_watt_hours"][:] = 10.0

	return values


def test_recorded_hours_can_be_read_back_per_series():
	result = DispatchResult(hour_count=2, house_count=3)

	result.record_hour(0, balanced_hour(3))

	assert result.hourly("pv_generation_watt_hours")[0].tolist() == [10.0, 10.0, 10.0]


def test_totals_add_up_the_hours_for_every_house():
	result = DispatchResult(hour_count=2, house_count=2)
	result.record_hour(0, balanced_hour(2))
	result.record_hour(1, balanced_hour(2))

	assert result.total_watt_hours("demand_served_watt_hours").tolist() == [20.0, 20.0]


def test_state_series_are_not_summed():
	result = DispatchResult(hour_count=1, house_count=1)

	with pytest.raises(ValueError, match="not a flow"):
		result.total_watt_hours("stored_watt_hours")


def test_a_broken_supply_balance_is_caught_with_the_hour_and_house():
	result = DispatchResult(hour_count=1, house_count=2)
	values = balanced_hour(2)
	values["curtailment_watt_hours"][1] = 5.0  # 5 Wh appears from nowhere in house 1

	with pytest.raises(ValueError, match="hour 0.*house 1"):
		result.verify_hour(0, values, tolerance_watt_hours=1e-9)


def test_a_broken_demand_balance_is_caught():
	result = DispatchResult(hour_count=1, house_count=1)
	values = balanced_hour(1)
	values["unmet_demand_watt_hours"][0] = 3.0  # served plus unmet now exceeds demand

	with pytest.raises(ValueError, match="demand"):
		result.verify_hour(0, values, tolerance_watt_hours=1e-9)


def test_a_balanced_hour_passes_the_check():
	DispatchResult(hour_count=1, house_count=2).verify_hour(
		0, balanced_hour(2), tolerance_watt_hours=1e-9
	)


def test_unknown_series_names_are_rejected():
	result = DispatchResult(hour_count=1, house_count=1)

	with pytest.raises(ValueError, match="Unknown series"):
		result.hourly("made_up_series")


def test_recorded_houses_must_exist():
	with pytest.raises(ValueError, match="outside the fleet"):
		DispatchResult(hour_count=1, house_count=2, recorded_house_indices=[5])


def test_a_seller_and_a_buyer_balance_when_sold_and_bought_energy_are_counted():
	# house 0 has 10 Wh of sun, uses nothing and sells 10 Wh; house 1 wants 10 Wh and buys all of it
	values = {name: np.zeros(2) for name in FLOW_SERIES + STATE_SERIES}
	values["pv_generation_watt_hours"][0] = 10.0
	values["energy_sold_watt_hours"][0] = 10.0
	values["demand_watt_hours"][1] = 10.0
	values["demand_served_watt_hours"][1] = 10.0
	values["energy_bought_watt_hours"][1] = 10.0

	DispatchResult(hour_count=1, house_count=2).verify_hour(0, values, tolerance_watt_hours=1e-9)


def test_selling_energy_that_was_never_there_is_caught():
	values = balanced_hour(1)
	values["energy_sold_watt_hours"][0] = 5.0
	result = DispatchResult(hour_count=1, house_count=1)

	with pytest.raises(ValueError, match="supply side"):
		result.verify_hour(0, values, tolerance_watt_hours=1e-9)


def test_sold_and_bought_energy_have_totals_like_the_other_flows():
	result = DispatchResult(hour_count=1, house_count=1)
	values = balanced_hour(1)
	values["energy_sold_watt_hours"][0] = 3.0

	result.record_hour(0, values)

	assert result.total_watt_hours("energy_sold_watt_hours").tolist() == [3.0]


def test_village_hourly_adds_every_house_even_ones_that_are_not_recorded():
	result = DispatchResult(hour_count=2, house_count=3, recorded_house_indices=[0])
	first = balanced_hour(3)
	first["stored_watt_hours"][:] = [1.0, 2.0, 4.0]
	result.record_hour(0, first)
	result.record_hour(1, balanced_hour(3))

	assert result.village_hourly("pv_generation_watt_hours").tolist() == [30.0, 30.0]
	assert result.village_hourly("stored_watt_hours").tolist() == [7.0, 0.0]


def test_village_hourly_is_read_only_and_refuses_a_fraction():
	result = DispatchResult(hour_count=1, house_count=2)
	result.record_hour(0, balanced_hour(2))

	with pytest.raises(ValueError):
		result.village_hourly("pv_generation_watt_hours")[0] = 1.0
	with pytest.raises(ValueError, match="cannot be added up"):
		result.village_hourly("state_of_charge_fraction")
