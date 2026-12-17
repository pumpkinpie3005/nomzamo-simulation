"""Edge cases of layout comparison: layouts that cannot be built, padding, and the cable lifetime."""

import pytest

from backend.app.engine.cable_size_selector import CableSizeSelector
from backend.app.engine.community_sizing_optimiser import CommunitySizingOptimiser
from backend.app.engine.converter_model import ConverterModel
from backend.app.engine.cost_assumptions import CostAssumptions
from backend.app.engine.electrical_limits import ElectricalLimits
from backend.app.engine.layout_comparer import LayoutComparer
from backend.app.engine.pooled_network_estimator import PooledNetworkEstimator
from backend.tests.two_house_layouts import (
	BUS,
	CATALOGUE,
	DEMAND,
	HOUSE_POWER,
	SUN,
	compare,
	star,
)


def test_a_layout_no_cable_can_serve_is_listed_apart_with_its_reasons():
	# 20 W drawn through 1000 m of even 16 mm2 (2.15 ohm loop) cannot be delivered at 12 V: the voltage collapses
	ranking = compare({"short": star(10.0), "far": star(1000.0)}, [[0.0, -20.0]])

	assert [layout.name for layout in ranking.ranked()] == ["short"]
	assert [layout.name for layout in ranking.unbuildable()] == ["far"]
	assert ranking.unbuildable()[0].total_rand_per_year() == float("inf")
	assert ranking.unbuildable()[0].chosen_cable_name() is None
	assert ranking.unbuildable()[0].failure_reasons()
	assert ranking.unbuildable()[0].cable_rand_per_year == 0.0


def test_with_no_buildable_layout_there_is_no_best_and_linking_does_not_pay():
	ranking = compare({"far": star(1000.0)}, [[0.0, -20.0]])

	assert ranking.best() is None
	assert ranking.saving_rand_per_year() is None
	assert not ranking.linking_pays()


def test_house_power_is_padded_with_zeros_for_junctions():
	# the hub is a junction: a solved network with 3 nodes needs 3 columns, and the comparer supplies the third
	ranking = compare({"short": star(10.0)})

	assert ranking.best().is_feasible()


def test_the_cable_is_spread_over_its_own_lifetime():
	# a 2-year cable life with no interest halves the 0.36 R of cable to 0.18 R a year
	costs = CostAssumptions(
		pv_rand_per_watt=1.0,
		pv_lifetime_years=1,
		battery_rand_per_watt_hour=1000.0,
		battery_lifetime_years=1,
		cable_lifetime_years=2,
		discount_rate=0.0,
	)
	built = LayoutComparer(
		PooledNetworkEstimator(BUS, typical_trade_watt_hours=10.0, max_voltage_swing_fraction=0.05),
		CommunitySizingOptimiser(costs),
		CableSizeSelector(
			CATALOGUE, BUS, ConverterModel(1.0, 0.0, 500.0), ElectricalLimits(0.05, 50.0)
		),
		ConverterModel(1.0, 0.0, 500.0),
		costs,
	)
	ranking = built.compare({"short": star(10.0)}, DEMAND, SUN, (1, 1), HOUSE_POWER, 0.0)

	assert ranking.best().cable_rand_per_year == pytest.approx(0.18, abs=1e-9)
