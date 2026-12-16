"""Checks that the shadow run is exactly the standalone engine run, stepped by hand."""

import numpy as np
import pytest

from backend.app.engine.hourly_dispatch_engine import HourlyDispatchEngine
from backend.app.engine.pv_fleet import PvFleet
from backend.app.engine.standalone_shadow_fleet import StandaloneShadowFleet
from backend.tests.reference_equipment import reference_battery

SOLAR = np.array([[0.0, 0.0], [0.5, 0.5], [1.0, 1.0], [0.0, 0.0]])  # four hours, two houses
DEMAND = np.array([[10.0, 30.0], [5.0, 5.0], [0.0, 60.0], [40.0, 40.0]])


def fleets():
	# two houses with different panels, same battery
	return PvFleet([100.0, 20.0]), reference_battery(capacity_watt_hours=[100.0, 100.0])


def test_the_shadow_matches_the_standalone_engine_hour_for_hour():
	pv, battery = fleets()
	expected = HourlyDispatchEngine().run(pv, battery.copy(), DEMAND, SOLAR)
	shadow = StandaloneShadowFleet(pv, battery)

	for hour in range(4):
		values = shadow.step(DEMAND[hour], SOLAR[hour])
		assert values["stored_watt_hours"].tolist() == pytest.approx(
			expected.hourly("stored_watt_hours")[hour].tolist()
		)

	assert shadow.unmet_watt_hours.tolist() == pytest.approx(
		expected.total_watt_hours("unmet_demand_watt_hours").tolist()
	)


def test_stepping_the_shadow_leaves_the_real_battery_alone():
	pv, battery = fleets()
	shadow = StandaloneShadowFleet(pv, battery)

	shadow.step(DEMAND[0], SOLAR[0])

	assert battery.stored_watt_hours.tolist() == [50.0, 50.0]
	assert shadow.stored_watt_hours[1] < 50.0


def test_served_plus_unmet_is_all_the_demand_so_far():
	pv, battery = fleets()
	shadow = StandaloneShadowFleet(pv, battery)

	for hour in range(4):
		shadow.step(DEMAND[hour], SOLAR[hour])

	assert (shadow.served_watt_hours + shadow.unmet_watt_hours).tolist() == pytest.approx(
		DEMAND.sum(axis=0).tolist()
	)


def test_the_copies_handed_out_cannot_change_the_shadow():
	pv, battery = fleets()
	shadow = StandaloneShadowFleet(pv, battery)

	shadow.unmet_watt_hours[:] = 99.0
	shadow.stored_watt_hours[:] = 99.0

	assert shadow.unmet_watt_hours.tolist() == [0.0, 0.0]
	assert shadow.stored_watt_hours.tolist() == [50.0, 50.0]
