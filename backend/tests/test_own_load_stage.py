"""Checks the first half of a networked hour against the independent dispatch engine."""

import numpy as np
import pytest

from backend.app.engine.hourly_dispatch_engine import HourlyDispatchEngine
from backend.app.engine.own_load_stage import OwnLoadStage
from backend.app.engine.pv_fleet import PvFleet
from backend.tests.reference_equipment import reference_battery


def stage(demand, factor, count=2):
	# reference battery (100 Wh, 20 Wh minimum, 90% efficient, start 50 Wh); 100 W panels
	pv, battery = (
		PvFleet(np.full(count, 100.0)),
		reference_battery(capacity_watt_hours=[100.0] * count),
	)

	return OwnLoadStage(pv, battery, demand, np.full(count, factor)), battery


def test_sun_covers_a_small_load_and_the_rest_is_spare():
	own, _ = stage([30.0, 30.0], 0.5)

	assert own.direct_use_watt_hours.tolist() == [30.0, 30.0]
	assert own.spare_solar_watt_hours.tolist() == [20.0, 20.0]
	assert own.unmet_watt_hours.tolist() == [0.0, 0.0]


def test_the_battery_serves_what_the_sun_cannot_and_demand_beyond_it_is_unmet():
	# no sun, 50 Wh stored, 20 Wh minimum, 90% efficient: 27 Wh can be delivered, 100 W limit is not reached
	own, battery = stage([40.0, 10.0], 0.0)

	assert own.battery_discharge_watt_hours.tolist() == pytest.approx([27.0, 10.0])
	assert own.unmet_watt_hours.tolist() == pytest.approx([13.0, 0.0])
	assert own.served_watt_hours.tolist() == pytest.approx([27.0, 10.0])
	assert battery.stored_watt_hours[1] < 50.0


def test_spare_solar_is_not_put_into_the_battery_yet():
	own, battery = stage([0.0, 0.0], 0.5)

	assert own.spare_solar_watt_hours.tolist() == [50.0, 50.0]
	assert battery.stored_watt_hours.tolist() == [50.0, 50.0]


def test_the_numbers_agree_with_the_independent_engine_for_the_parts_they_share():
	pv, battery = PvFleet(np.full(2, 100.0)), reference_battery(capacity_watt_hours=[100.0, 100.0])
	alone = HourlyDispatchEngine.dispatch_one_hour(
		pv,
		reference_battery(capacity_watt_hours=[100.0, 100.0]),
		np.array([40.0, 10.0]),
		np.array([0.2, 0.2]),
	)
	own = OwnLoadStage(pv, battery, np.array([40.0, 10.0]), np.array([0.2, 0.2]))

	assert own.served_watt_hours.tolist() == pytest.approx(
		alone["demand_served_watt_hours"].tolist()
	)
	assert own.unmet_watt_hours.tolist() == pytest.approx(alone["unmet_demand_watt_hours"].tolist())
