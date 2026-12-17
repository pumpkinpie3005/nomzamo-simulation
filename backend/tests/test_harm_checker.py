"""Checks the two harm checks by hand: money and unmet demand, each against the standalone twin."""

import pytest

from backend.app.engine.harm_checker import HarmChecker


def check(bill, unmet, alone):
	return HarmChecker().check(bill, unmet, alone)


def test_a_house_that_earns_and_is_served_as_well_is_not_worse_off():
	report = check([-0.05], [10.0], [10.0])

	assert report.no_house_worse_off()
	assert report.worse_off_count() == 0


def test_a_house_with_a_positive_bill_is_worse_off_on_money_only():
	report = check([0.02], [5.0], [5.0])

	assert report.worse_on_money.tolist() == [True]
	assert report.worse_on_service.tolist() == [False]
	assert report.worse_off_count() == 1


def test_a_house_with_more_unmet_demand_than_its_twin_is_worse_off_on_service_only():
	report = check([-0.01], [12.0], [10.0])

	assert report.worse_on_money.tolist() == [False]
	assert report.worse_on_service.tolist() == [True]


def test_a_house_worse_on_both_counts_is_counted_once():
	report = check([0.5, 0.0], [20.0, 0.0], [10.0, 0.0])

	assert report.worse_off.tolist() == [True, False]
	assert report.worse_off_count() == 1


def test_less_unmet_demand_than_the_twin_is_an_improvement_not_harm():
	assert check([0.0], [3.0], [10.0]).no_house_worse_off()


def test_rounding_noise_is_not_reported_as_harm():
	assert check([1e-9], [10.0 + 1e-9], [10.0]).no_house_worse_off()


def test_a_bill_just_over_the_tolerance_is_harm():
	assert not check([2e-6], [0.0], [0.0]).no_house_worse_off()


def test_extra_unmet_demand_just_over_the_tolerance_is_harm():
	assert not check([0.0], [2e-6], [0.0]).no_house_worse_off()


def test_custom_tolerances_are_used():
	checker = HarmChecker(money_tolerance_rand=0.1, service_tolerance_watt_hours=5.0)

	assert checker.check([0.05], [14.0], [10.0]).no_house_worse_off()
	assert not checker.check([0.2], [10.0], [10.0]).no_house_worse_off()
	assert not checker.check([0.0], [16.0], [10.0]).no_house_worse_off()


def test_the_answers_handed_out_are_copies():
	report = check([0.5], [20.0], [10.0])

	report.worse_on_money[:] = False
	report.worse_on_service[:] = False

	assert report.worse_off_count() == 1


@pytest.mark.parametrize(
	"arguments",
	[([0.0], [0.0, 1.0], [0.0]), ([0.0], [0.0], [0.0, 1.0]), ([[0.0]], [[0.0]], [[0.0]])],
)
def test_wrong_shapes_are_refused(arguments):
	with pytest.raises(ValueError, match="per house"):
		check(*arguments)


def test_exactly_the_tolerance_is_not_harm():
	checker = HarmChecker(money_tolerance_rand=0.5, service_tolerance_watt_hours=2.0)

	assert checker.check([0.5], [12.0], [10.0]).no_house_worse_off()


def test_a_positive_bill_is_not_harm_when_service_improved():
	report = check([0.5], [3.0], [10.0])

	assert report.worse_on_money.tolist() == [False]
	assert report.no_house_worse_off()


def test_a_gain_of_exactly_the_tolerance_is_not_an_improvement():
	checker = HarmChecker(money_tolerance_rand=0.0, service_tolerance_watt_hours=2.0)

	assert checker.check([0.5], [8.0], [10.0]).worse_on_money.tolist() == [True]
	assert checker.check([0.5], [7.9], [10.0]).worse_on_money.tolist() == [False]
