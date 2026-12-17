"""Checks the yearly cost of equipment by hand."""

import pytest
from pydantic import ValidationError

from backend.app.engine.cost_assumptions import CostAssumptions


def test_a_ten_year_life_at_ten_percent_costs_16_27_percent_of_the_price_each_year():
	# 0.1 x 1.1^10 / (1.1^10 - 1) = 0.1627
	costs = CostAssumptions(pv_rand_per_watt=10.0, pv_lifetime_years=10, discount_rate=0.10)

	assert costs.capital_recovery_factor(10) == pytest.approx(0.162745, abs=1e-6)
	assert costs.pv_rand_per_watt_per_year() == pytest.approx(1.62745, abs=1e-5)


def test_with_no_interest_the_price_is_spread_evenly():
	costs = CostAssumptions(
		battery_rand_per_watt_hour=5.0, battery_lifetime_years=10, discount_rate=0.0
	)

	assert costs.battery_rand_per_watt_hour_per_year() == pytest.approx(0.5)


def test_a_longer_life_costs_less_per_year():
	short = CostAssumptions(pv_lifetime_years=10).pv_rand_per_watt_per_year()
	long = CostAssumptions(pv_lifetime_years=25).pv_rand_per_watt_per_year()

	assert long < short


def test_the_defaults_come_from_the_defaults_file():
	costs = CostAssumptions()

	assert costs.pv_rand_per_watt == 12.0
	assert costs.battery_lifetime_years == 10


@pytest.mark.parametrize(
	"changes",
	[{"pv_rand_per_watt": -1.0}, {"pv_lifetime_years": 0}, {"discount_rate": -0.1}, {"extra": 1}],
)
def test_bad_values_are_refused(changes):
	with pytest.raises(ValidationError):
		CostAssumptions(**changes)


def test_the_assumptions_cannot_be_changed_once_made():
	with pytest.raises(ValidationError):
		CostAssumptions().discount_rate = 0.5


def test_cable_cost_is_spread_over_the_cable_lifetime():
	# R1000 of cable over 25 years at 10%: factor 0.1 x 1.1^25 / (1.1^25 - 1) = 0.110168
	costs = CostAssumptions(cable_lifetime_years=25, discount_rate=0.10)

	assert costs.cable_rand_per_year(1000.0) == pytest.approx(110.168, abs=1e-3)


def test_cable_life_must_be_above_zero():
	with pytest.raises(ValidationError):
		CostAssumptions(cable_lifetime_years=0)
