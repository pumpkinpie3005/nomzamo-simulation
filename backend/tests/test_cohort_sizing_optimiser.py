"""Checks sizing against hand calculations and against the simulator. Battery efficiencies are 95% each way by default."""

import numpy as np
import pytest

from backend.app.engine.battery_fleet import BatteryFleet
from backend.app.engine.cohort_sizing_optimiser import CohortSizingOptimiser
from backend.app.engine.cost_assumptions import CostAssumptions
from backend.app.engine.hourly_dispatch_engine import HourlyDispatchEngine
from backend.app.engine.pv_fleet import PvFleet

# free money, so the answer is about energy only: 1 R per panel watt per year and 0.1 R per battery Wh per year
UNIT_COSTS = CostAssumptions(
	pv_rand_per_watt=1.0,
	pv_lifetime_years=1,
	battery_rand_per_watt_hour=0.1,
	battery_lifetime_years=1,
	discount_rate=0.0,
)


def optimise(demand, sun, target=0.0, costs=UNIT_COSTS, **rules):
	return CohortSizingOptimiser(costs, **rules).optimise(demand, sun, target)


def test_one_hour_with_full_service_needs_a_panel_that_covers_the_load_and_no_battery():
	result = optimise([10.0], [1.0])

	assert result.panel_watts == pytest.approx(10.0, abs=1e-6)
	assert result.battery_watt_hours == pytest.approx(0.0, abs=1e-6)
	assert result.annual_cost_rand == pytest.approx(10.0, abs=1e-5)


def test_allowing_five_percent_unmet_shrinks_the_panel_by_five_percent():
	result = optimise([10.0], [1.0], target=0.05)

	assert result.panel_watts == pytest.approx(9.5, abs=1e-6)
	assert result.unmet_fraction == pytest.approx(0.05, abs=1e-6)


def test_sun_by_day_and_load_by_night_needs_a_battery_to_carry_it():
	# 10 Wh needed at night means 10 / 0.95 = 10.526 Wh leaves the battery, so 10.526 / 0.95 = 11.080 W of panel
	# charges it, and the battery must hold the half it starts with plus 10.526 Wh: 0.5C + 10.526 = C, so C = 21.053 Wh
	result = optimise([0.0, 10.0], [1.0, 0.0])

	assert result.panel_watts == pytest.approx(11.0803, abs=1e-3)
	assert result.battery_watt_hours == pytest.approx(21.0526, abs=1e-3)
	assert result.annual_cost_rand == pytest.approx(11.0803 + 0.1 * 21.0526, abs=1e-3)


def test_a_house_with_no_demand_needs_nothing():
	result = optimise([0.0, 0.0], [1.0, 0.0])

	assert result.panel_watts == pytest.approx(0.0, abs=1e-6)
	assert result.battery_watt_hours == pytest.approx(0.0, abs=1e-6)
	assert result.unmet_fraction == 0.0


def test_a_dearer_battery_is_used_less_when_panels_can_do_the_job():
	# two days: the sun shines in every hour, so a bigger panel replaces storage if storage is costly
	demand = [5.0] * 24
	sun = [0.0] * 6 + [1.0] * 12 + [0.0] * 6
	cheap = optimise(
		demand,
		sun,
		costs=CostAssumptions(
			battery_rand_per_watt_hour=0.01, battery_lifetime_years=1, discount_rate=0
		),
	)
	dear = optimise(
		demand,
		sun,
		costs=CostAssumptions(
			battery_rand_per_watt_hour=100.0, battery_lifetime_years=1, discount_rate=0
		),
	)

	assert dear.battery_watt_hours <= cheap.battery_watt_hours + 1e-6


def test_the_sized_equipment_meets_the_target_when_simulated_hour_by_hour():
	# the simulator uses the same battery rules, so the equipment the programme chose must really deliver the service
	generator = np.random.default_rng(2)
	hours = np.arange(72) % 24
	sun = np.clip(np.sin((hours - 6) / 12 * np.pi), 0.0, None) * generator.uniform(0.6, 1.0, 72)
	demand = generator.uniform(2.0, 12.0, 72)
	result = optimise(demand, sun, target=0.05, costs=CostAssumptions())
	run = HourlyDispatchEngine().run(
		PvFleet([result.panel_watts]),
		BatteryFleet([result.battery_watt_hours]),
		demand[:, None],
		sun[:, None],
	)
	simulated_unmet = run.total_watt_hours("unmet_demand_watt_hours")[0] / demand.sum()

	assert simulated_unmet <= 0.05 + 1e-6


def test_a_cohort_costs_the_per_house_cost_times_its_houses():
	result = optimise([10.0], [1.0])

	assert result.cost_for_houses_rand(40) == pytest.approx(400.0, abs=1e-3)


def test_battery_rules_can_be_changed():
	# a worse battery needs more of everything for the same service
	good = optimise([0.0, 10.0], [1.0, 0.0])
	poor = optimise([0.0, 10.0], [1.0, 0.0], charge_efficiency=0.7, discharge_efficiency=0.7)

	assert poor.panel_watts > good.panel_watts


@pytest.mark.parametrize("bad_target", [-0.1, 1.5])
def test_a_target_outside_zero_to_one_is_refused(bad_target):
	with pytest.raises(ValueError, match="between 0 and 1"):
		optimise([10.0], [1.0], target=bad_target)


def test_demand_and_sun_of_different_lengths_are_refused():
	with pytest.raises(ValueError, match="every hour"):
		optimise([10.0, 5.0], [1.0])


def test_a_charge_power_limit_that_is_too_small_makes_full_service_impossible():
	# one sunny hour then a 10 Wh night load, but the battery can take at most 5 Wh in an hour
	with pytest.raises(ValueError, match="could not be solved"):
		optimise([0.0, 10.0], [1.0, 0.0], max_charge_power_watts=5.0)


def test_the_cost_uses_each_price_for_its_own_equipment():
	costs = CostAssumptions(
		pv_rand_per_watt=3.0,
		pv_lifetime_years=1,
		battery_rand_per_watt_hour=0.5,
		battery_lifetime_years=1,
		discount_rate=0.0,
	)
	result = optimise([0.0, 10.0], [1.0, 0.0], costs=costs)

	assert result.annual_cost_rand == pytest.approx(
		3.0 * result.panel_watts + 0.5 * result.battery_watt_hours
	)
