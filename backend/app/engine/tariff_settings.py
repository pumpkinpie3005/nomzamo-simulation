"""Prices for traded energy. Typed in R per kWh, used by the engine in R per Wh (assumption A2)."""

from pydantic import BaseModel, ConfigDict, Field

from backend.app import defaults
from backend.app.engine import units


class TariffSettings(BaseModel):
	"""The solar price, the non-solar price and the network fee, all editable by the user."""

	model_config = ConfigDict(frozen=True, extra="forbid")

	solar_rand_per_kilowatt_hour: float = Field(
		default=defaults.SOLAR_TARIFF_RAND_PER_KILOWATT_HOUR, ge=0
	)
	non_solar_rand_per_kilowatt_hour: float = Field(
		default=defaults.NON_SOLAR_TARIFF_RAND_PER_KILOWATT_HOUR, ge=0
	)
	network_fee_rand_per_kilowatt_hour: float = Field(
		default=defaults.NETWORK_FEE_RAND_PER_KILOWATT_HOUR, ge=0
	)

	def solar_rand_per_watt_hour(self):
		# the engine multiplies prices by energy in Wh

		return units.rand_per_kilowatt_hour_to_rand_per_watt_hour(self.solar_rand_per_kilowatt_hour)

	def non_solar_rand_per_watt_hour(self):
		# price of energy that came out of a battery rather than straight from a panel

		return units.rand_per_kilowatt_hour_to_rand_per_watt_hour(
			self.non_solar_rand_per_kilowatt_hour
		)

	def network_fee_rand_per_watt_hour(self):
		# fee charged on energy delivered across the network

		return units.rand_per_kilowatt_hour_to_rand_per_watt_hour(
			self.network_fee_rand_per_kilowatt_hour
		)
