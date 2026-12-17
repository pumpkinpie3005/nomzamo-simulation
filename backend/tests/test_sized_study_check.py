"""Checks the hour-by-hour check of a sized village on two houses, one of each cohort, over two days.

The sun gives 10 W of panel (hour of day / 24) x 10 W Wh. Every house wants 4 Wh each hour, 192 Wh in two days.
With the same 10 W panel and no battery a house is short by 4 - 10 x hour / 24 in hours 0 to 9 of each day:
2 x (40 - 0.41667 x 45) = 42.5 Wh. Both houses are short at the same hours, so neither has spare sun to sell.
"""

import numpy as np
import pytest

from backend.app.engine.community_sizing_result import CommunitySizingResult
from backend.app.engine.converter_model import ConverterModel
from backend.app.engine.demand_profile_source import DemandProfileSource
from backend.app.engine.sized_study_check import SizedStudyCheck
from backend.tests.flow_examples import network_with_lengths
from backend.tests.study_examples import inputs


class FourWattHours(DemandProfileSource):
	"""Every house wants 4 Wh in every hour."""

	def demand_for_days(self, population, time_axis, first_day, stop_day):
		hours = time_axis.hours_in_days(first_day, stop_day)

		return np.full((hours.size, population.count), 4.0)


class SizedLayout:
	"""Stands in for a ranked layout: all the check needs from it is its sizing."""

	def __init__(self, panel_watts, battery_watt_hours):
		zeros = np.zeros(2)
		self.sizing = CommunitySizingResult(
			(1, 1),
			(np.array(panel_watts), np.array(battery_watt_hours)),
			zeros,
			(zeros, zeros),
			zeros,
		)


def check(panels, batteries=(0.0, 0.0), protect_sellers=True, **extra):
	study = inputs(
		day_count=2,
		shares=(50.0, 50.0),
		house_count=2,
		demand_source=FourWattHours(),
		protect_sellers=protect_sellers,
	)
	profiles = study.cohort_profiles()
	topology = network_with_lengths([2, 2, -1], [20.0, 20.0], 2)
	checker = SizedStudyCheck(ConverterModel(0.9, 0.0, 500.0), 12.0, 0.5)
	result = checker.run(study, profiles, SizedLayout(panels, batteries), topology, **extra)

	return study, result


def test_the_sized_equipment_is_what_the_village_is_simulated_with():
	study, result = check([10.0, 10.0])

	assert result.population.pv_fleet().rated_peak_watts.tolist() == [10.0, 10.0]
	assert study.population.pv_fleet().rated_peak_watts.tolist() == [50.0, 50.0]


def test_two_identical_houses_do_not_trade_and_are_short_by_the_hand_figure():
	_, result = check([10.0, 10.0])

	assert result.study_result.unmet_watt_hours.tolist() == pytest.approx([42.5, 42.5])
	assert result.unmet_fraction_by_house().tolist() == pytest.approx([42.5 / 192] * 2)
	assert result.energy_sold_watt_hours() == 0.0
	assert result.harm_report().no_house_worse_off


def test_balance_error_is_zero_and_cable_loss_is_none_without_trade():
	_, result = check([10.0, 10.0])

	assert result.balance_error_watt_hours() == pytest.approx(0.0, abs=1e-9)
	assert result.cable_loss_watt_hours() == 0.0


def test_the_target_decides_which_houses_and_cohorts_meet_it():
	# short by 22.1% of demand: that fails a 5% target and meets a 25% target
	_, result = check([10.0, 10.0])
	lenient = type(result)(result.study_result, result.population, 0.25)

	assert result.houses_meeting_target() == 0
	assert lenient.houses_meeting_target() == 2
	assert result.cohorts_meeting_target() == {"a": False, "b": False}
	assert lenient.cohorts_meeting_target() == {"a": True, "b": True}
	assert result.unmet_fraction_by_cohort()["a"] == pytest.approx(42.5 / 192)


def test_a_house_with_a_panel_sells_to_a_house_without_one():
	# house of cohort a has 40 W and b has nothing: b would be short of its whole 192 Wh alone
	study, result = check([40.0, 0.0])
	seller = int(study.population.houses_in_cohort("a")[0])
	buyer = int(study.population.houses_in_cohort("b")[0])

	assert result.energy_sold_watt_hours() > 0
	assert result.study_result.unmet_watt_hours[buyer] < 192.0
	assert result.study_result.totals.net_bill_rand[seller] < 0
	assert result.study_result.totals.net_bill_rand[buyer] > 0
	assert result.cable_loss_watt_hours() > 0
	assert result.balance_error_watt_hours() == pytest.approx(0.0, abs=1e-9)
	assert result.study_result.standalone_unmet_watt_hours[buyer] == pytest.approx(192.0)


def test_turning_off_the_seller_protection_lets_a_seller_sell_more():
	# cohort a has a 40 W panel and a 100 Wh battery: unprotected it also sells from its battery
	_, protected = check([40.0, 0.0], [100.0, 0.0], protect_sellers=True)
	_, unprotected = check([40.0, 0.0], [100.0, 0.0], protect_sellers=False)

	assert unprotected.energy_sold_watt_hours() > protected.energy_sold_watt_hours()


def test_a_house_that_misses_the_target_by_nothing_still_meets_it():
	# the target equals the house's own short share, so rounding noise must not fail it
	_, result = check([10.0, 10.0])
	exact = type(result)(result.study_result, result.population, 42.5 / 192)

	assert exact.houses_meeting_target() == 2


class NoDemand(DemandProfileSource):
	"""Nobody wants anything."""

	def demand_for_days(self, population, time_axis, first_day, stop_day):
		return np.zeros((time_axis.hours_in_days(first_day, stop_day).size, population.count))


def test_a_village_with_no_demand_has_no_unmet_share_anywhere():
	study = inputs(day_count=2, shares=(50.0, 50.0), house_count=2, demand_source=NoDemand())
	topology = network_with_lengths([2, 2, -1], [20.0, 20.0], 2)
	checker = SizedStudyCheck(ConverterModel(0.9, 0.0, 500.0), 12.0, 0.5)
	result = checker.run(
		study, study.cohort_profiles(), SizedLayout([10.0, 10.0], [0.0, 0.0]), topology
	)

	assert result.unmet_fraction_by_house().tolist() == [0.0, 0.0]
	assert result.unmet_fraction_by_cohort() == {"a": 0.0, "b": 0.0}
	assert result.cohorts_meeting_target() == {"a": True, "b": True}
