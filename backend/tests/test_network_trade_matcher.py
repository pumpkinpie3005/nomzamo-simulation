"""Checks the trade matcher on small networks worked by hand. Converters are 100% efficient unless said."""

import pytest

from backend.tests.trade_examples import star_matcher


def test_a_seller_with_enough_supply_serves_the_buyer_in_full_and_sends_a_little_more_for_the_loss():
	# tiny cables (1 m, 0.01376 ohm) so the loss is small; 30 Wh wanted, 100 Wh on offer
	matcher = star_matcher([1.0, 1.0])

	result = matcher.match([100.0, 0.0], [0.0, 30.0])

	assert result.received_watt_hours.tolist() == pytest.approx([0.0, 30.0])
	assert 30.0 < result.sent_watt_hours[0] < 30.2
	assert result.balance_error_watt_hours() == pytest.approx(0.0, abs=1e-9)


def test_loss_is_current_squared_times_resistance_on_both_cables():
	# 30 Wh delivered at 12 V is 2.5 A, each cable 0.01376 ohm: 2 x 2.5^2 x 0.01376 = 0.172 Wh
	result = star_matcher([1.0, 1.0]).match([100.0, 0.0], [0.0, 30.0])

	assert result.cable_loss_watt_hours == pytest.approx(0.172, rel=0.01)
	assert result.sent_watt_hours[0] == pytest.approx(30.0 + result.cable_loss_watt_hours)


def test_when_sellers_are_short_every_buyer_gets_the_same_share():
	# 20 Wh on offer, 20 + 20 wanted: each buyer gets about half of what they asked, less the loss
	result = star_matcher([1.0, 1.0, 1.0]).match([20.0, 0.0, 0.0], [0.0, 20.0, 20.0])
	received = result.received_watt_hours

	assert result.sent_watt_hours[0] == pytest.approx(20.0)
	assert received[1] == pytest.approx(received[2])
	assert received[1] + received[2] < 20.0
	assert result.balance_error_watt_hours() == pytest.approx(0.0, abs=1e-9)


def test_two_sellers_share_the_sale_in_proportion_to_what_they_offer():
	result = star_matcher([1.0] * 3).match([60.0, 30.0, 0.0], [0.0, 0.0, 45.0])
	sent = result.sent_watt_hours

	assert sent[0] == pytest.approx(2 * sent[1])
	assert sent.sum() == pytest.approx(45.0 + result.cable_loss_watt_hours)


def test_converters_lose_energy_at_both_ends():
	# 0.9 efficient at each end: 30 Wh delivered needs 30 / 0.81 = 37.04 Wh sent, with no cable loss to speak of
	result = star_matcher([0.001, 0.001], efficiency=0.9).match([100.0, 0.0], [0.0, 30.0])

	assert result.sent_watt_hours[0] == pytest.approx(30.0 / 0.81, rel=1e-4)
	assert result.converter_loss_watt_hours == pytest.approx(30.0 / 0.81 - 30.0, rel=1e-3)
	assert result.balance_error_watt_hours() == pytest.approx(0.0, abs=1e-9)


def test_no_sellers_or_no_buyers_means_no_trade():
	matcher = star_matcher([1.0, 1.0])

	assert matcher.match([0.0, 0.0], [0.0, 30.0]).sent_watt_hours.tolist() == [0.0, 0.0]
	assert matcher.match([30.0, 0.0], [0.0, 0.0]).received_watt_hours.tolist() == [0.0, 0.0]


@pytest.mark.parametrize(
	("sellable", "wanted", "message"),
	[
		([1.0], [0.0, 1.0], "one sellable and one wanted"),
		([-1.0, 0.0], [0.0, 1.0], "cannot be negative"),
		([0.0, 0.0], [0.0, -1.0], "cannot be negative"),
		([5.0, 0.0], [5.0, 0.0], "cannot sell and buy"),
	],
)
def test_bad_inputs_are_a_plain_error(sellable, wanted, message):
	with pytest.raises(ValueError, match=message):
		star_matcher([1.0, 1.0]).match(sellable, wanted)
