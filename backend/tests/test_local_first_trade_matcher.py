"""Checks the local-first matcher by hand: who is served first, who pays the loss, and that energy balances."""

import numpy as np
import pytest

from backend.tests.local_trade_examples import BUS, NEAR, matcher_for, user_example_matcher, zeros


def test_a_buyer_is_served_by_two_near_sellers_before_a_far_seller_who_has_plenty():
	# the far house offers 200 Wh, two near houses 30 Wh each, the buyer wants 50 Wh
	result = user_example_matcher().match([30, 30, 200, 0, 0], zeros(), [0, 0, 0, 50, 0])

	assert result.solar.sent_watt_hours[2] == 0.0
	assert result.solar.sent_watt_hours[0] == pytest.approx(result.solar.sent_watt_hours[1])
	assert result.received_watt_hours[3] == pytest.approx(50.0 - 0.6, abs=0.7)


def test_the_far_seller_fills_in_what_the_near_sellers_cannot_cover():
	# the far house is 20 m away here, so its cable is long but usable
	result = user_example_matcher(far_metres=20.0).match(
		[10, 10, 200, 0, 0], zeros(), [0, 0, 0, 30, 0]
	)

	assert result.received_watt_hours[3] == pytest.approx(30.0, abs=0.01)
	assert result.solar.sent_watt_hours[2] > 5.0
	assert result.solar.sent_watt_hours[0] == pytest.approx(10.0)


def test_energy_balances_with_cable_loss_and_converter_loss():
	result = user_example_matcher().match([30, 30, 200, 0, 0], zeros(), [0, 0, 0, 50, 0])

	assert result.cable_loss_watt_hours > 0.0
	assert result.balance_error_watt_hours() == pytest.approx(0.0, abs=1e-9)


def test_a_far_buyer_is_charged_for_more_loss_than_a_near_buyer():
	# the same 20 Wh bought from the same seller over a short and over a long cable
	near = matcher_for([2, 2, -1], [5.0, 5.0], 2).match([30, 0], [0, 0], [0, 20])
	far = matcher_for([2, 2, -1], [5.0, 500.0], 2).match([30, 0], [0, 0], [0, 20])

	assert far.cable_loss_watt_hours > 10 * near.cable_loss_watt_hours
	assert far.solar.sent_for_buyers_watt_hours[1] > near.solar.sent_for_buyers_watt_hours[1]


def test_loss_on_a_single_pair_is_the_flow_squared_times_the_loop_resistance_over_the_bus_voltage_squared():
	# seller 0 and buyer 1, 100 m of 2.5 mm2 copper each way: the same flow S crosses both cables (first order),
	# so the loss is S squared times both resistances over V squared, and S = received + loss
	matcher = matcher_for([2, 2, -1], [100.0, 100.0], 2)
	result = matcher.match([30, 0], [0, 0], [0, 5])
	loop_ohms = (
		2 * 0.0172 * 100.0 / 2.5
	)  # ohms: resistivity (ohm mm2/m) times length, out and back, over area
	sent = result.solar.sent_watt_hours[0]

	assert result.cable_loss_watt_hours == pytest.approx(sent**2 * 2 * loop_ohms / BUS**2, rel=1e-6)
	assert sent == pytest.approx(5.0 + result.cable_loss_watt_hours, rel=1e-6)


def test_solar_is_sold_before_battery_energy():
	result = user_example_matcher().match([30, 0, 0, 0, 0], [0, 30, 0, 0, 0], [0, 0, 0, 20, 0])

	assert result.solar.sent_watt_hours[0] > 19.0
	assert result.storage.sent_watt_hours.sum() == pytest.approx(0.0, abs=1e-9)


def test_battery_energy_covers_what_solar_cannot():
	result = user_example_matcher().match([10, 0, 0, 0, 0], [0, 30, 0, 0, 0], [0, 0, 0, 20, 0])

	assert result.storage.sent_watt_hours[1] > 9.0
	assert result.received_watt_hours[3] == pytest.approx(20.0, abs=0.2)


def test_nothing_offered_or_wanted_trades_nothing():
	result = user_example_matcher().match(zeros(), zeros(), zeros())

	assert result.total_traded_watt_hours() == 0.0
	assert result.balance_error_watt_hours() == 0.0


def test_converter_efficiency_costs_energy_at_both_ends():
	matcher = matcher_for([2, 2, -1], [NEAR, NEAR], 2, efficiency=0.9)
	result = matcher.match([100, 0], [0, 0], [0, 50])

	assert result.received_watt_hours[1] == pytest.approx(50.0)
	assert result.solar.sent_watt_hours[0] == pytest.approx(50.0 / 0.81, rel=1e-6)
	assert result.converter_loss_watt_hours == pytest.approx(50.0 / 0.81 - 50.0, rel=1e-6)
	assert result.balance_error_watt_hours() == pytest.approx(0.0, abs=1e-9)


def test_the_converter_rating_limits_what_a_pair_of_houses_can_trade():
	# rated 10 W for a one hour step: the seller sends at most 10 Wh, 9 reaches the bus, 8.1 leaves the buyer
	matcher = matcher_for([2, 2, -1], [NEAR, NEAR], 2, efficiency=0.9, rated=10.0)
	result = matcher.match([100, 0], [0, 0], [0, 50])

	assert result.received_watt_hours[1] == pytest.approx(8.1, rel=1e-6)


def test_a_sellers_converter_rating_limits_what_it_can_send():
	matcher = matcher_for([2, 2, -1], [NEAR, NEAR], 2, rated=10.0)
	result = matcher.match([100, 0], [0, 0], [0, 50])

	assert result.solar.sent_watt_hours[0] == pytest.approx(10.0, rel=1e-6)


def test_the_buyers_charged_shares_add_up_to_what_the_sellers_sent():
	result = user_example_matcher().match([30, 30, 200, 0, 0], zeros(), [0, 0, 0, 50, 0])

	assert result.solar.sent_for_buyers_watt_hours.sum() == pytest.approx(
		result.solar.sent_watt_hours.sum()
	)


def test_a_house_that_both_sells_and_buys_is_refused():
	with pytest.raises(ValueError, match="sell and buy"):
		user_example_matcher().match([10, 0, 0, 0, 0], zeros(), [5, 0, 0, 0, 0])


def test_negative_amounts_are_refused():
	with pytest.raises(ValueError, match="negative"):
		user_example_matcher().match([-1, 0, 0, 0, 0], zeros(), zeros())


def test_the_wrong_number_of_houses_is_refused():
	with pytest.raises(ValueError, match="per house"):
		user_example_matcher().match([1, 2], zeros(), zeros())


def test_no_energy_appears_from_nowhere_when_nobody_wants_any():
	result = user_example_matcher().match([30, 30, 200, 0, 0], zeros(), zeros())

	assert np.all(result.sent_watt_hours == 0.0)
