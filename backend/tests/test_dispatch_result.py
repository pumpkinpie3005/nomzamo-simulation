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
