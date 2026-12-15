"""Checks the prices houses pay and earn for traded energy (assumptions D4 and D5)."""

import pytest
from pydantic import ValidationError

from backend.app import defaults
from backend.app.engine.tariff_settings import TariffSettings


def test_default_prices_come_from_the_defaults_file():
	tariffs = TariffSettings()

	assert tariffs.solar_rand_per_kilowatt_hour == defaults.SOLAR_TARIFF_RAND_PER_KILOWATT_HOUR
	assert (
		tariffs.non_solar_rand_per_kilowatt_hour == defaults.NON_SOLAR_TARIFF_RAND_PER_KILOWATT_HOUR
	)
	assert tariffs.network_fee_rand_per_kilowatt_hour == defaults.NETWORK_FEE_RAND_PER_KILOWATT_HOUR


def test_prices_can_be_changed_by_the_user():
	tariffs = TariffSettings(solar_rand_per_kilowatt_hour=1.5)

	assert tariffs.solar_rand_per_kilowatt_hour == 1.5


def test_prices_are_given_to_the_engine_per_watt_hour():
	# R2 per kWh is R0.002 per Wh (assumption A2: kWh on screen, Wh inside)
	tariffs = TariffSettings(
		solar_rand_per_kilowatt_hour=2.0,
		non_solar_rand_per_kilowatt_hour=3.0,
		network_fee_rand_per_kilowatt_hour=0.5,
	)

	assert tariffs.solar_rand_per_watt_hour() == pytest.approx(0.002)
	assert tariffs.non_solar_rand_per_watt_hour() == pytest.approx(0.003)
	assert tariffs.network_fee_rand_per_watt_hour() == pytest.approx(0.0005)


def test_the_prototype_hand_calculation_of_a_thirty_watt_hour_trade_still_holds():
	# lossless 30 Wh trade: seller credit R0.06, fee R0.015, buyer pays R0.075
	tariffs = TariffSettings(
		solar_rand_per_kilowatt_hour=2.0, network_fee_rand_per_kilowatt_hour=0.5
	)
	credit = 30 * tariffs.solar_rand_per_watt_hour()
	fee = 30 * tariffs.network_fee_rand_per_watt_hour()

	assert credit == pytest.approx(0.06)
	assert fee == pytest.approx(0.015)
	assert credit + fee == pytest.approx(0.075)


def test_a_negative_price_is_rejected():
	with pytest.raises(ValidationError):
		TariffSettings(network_fee_rand_per_kilowatt_hour=-0.1)
