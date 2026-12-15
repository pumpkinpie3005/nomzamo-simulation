"""Checks the new engine against answers from the earlier, verified two-house prototype.

The fixture was made once by running the prototype's standalone dispatch on fixed inputs.
Both engines use the same rules, so every hour of every series must agree.
"""

import json
from pathlib import Path

import numpy as np
import pytest

from backend.app.engine.battery_fleet import BatteryFleet
from backend.app.engine.hourly_dispatch_engine import HourlyDispatchEngine
from backend.app.engine.pv_fleet import PvFleet

FIXTURE_FILE = Path(__file__).parent / "fixtures" / "prototype_standalone_cases.json"
SCENARIOS = json.loads(FIXTURE_FILE.read_text())["scenarios"]


def run_new_engine(scenario):
	# build the same houses the prototype ran and dispatch them with the new engine
	houses = scenario["houses"]
	pv_fleet = PvFleet(rated_peak_watts=[house["pv_rating_watts"] for house in houses])
	battery_fleet = BatteryFleet(
		capacity_watt_hours=[house["capacity_watt_hours"] for house in houses],
		**scenario["battery"],
	)

	return HourlyDispatchEngine().run(
		pv_fleet,
		battery_fleet,
		np.array(scenario["demand_watt_hours"]),
		np.array(scenario["solar_factors"]),
	)


@pytest.mark.parametrize("scenario", SCENARIOS, ids=lambda scenario: scenario["name"])
def test_new_engine_matches_the_prototype_hour_by_hour(scenario):
	result = run_new_engine(scenario)

	for series_name, expected in scenario["expected"].items():
		np.testing.assert_allclose(
			result.hourly(series_name), expected, atol=1e-9, err_msg=series_name
		)


def test_the_fixture_exercises_every_kind_of_flow():
	# guards against a fixture so gentle that every series is zero and the match means nothing
	for series_name in (
		"unmet_demand_watt_hours",
		"curtailment_watt_hours",
		"charge_watt_hours",
		"discharge_watt_hours",
	):
		total = sum(np.sum(scenario["expected"][series_name]) for scenario in SCENARIOS)
		assert total > 0, series_name


def test_the_fixture_has_the_expected_scenarios():
	assert [scenario["name"] for scenario in SCENARIOS] == [
		"night_drain",
		"clear_two_days",
		"cloudy_week",
		"edge_cases",
		"power_limits_bind",
	]
