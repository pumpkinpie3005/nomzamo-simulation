"""What equipment costs and how that cost is spread over its life (assumption E1)."""

from pydantic import BaseModel, ConfigDict, Field

from backend.app import defaults


class CostAssumptions(BaseModel):
	"""All editable. Cables are included here, so a whole village is costed with one set of numbers."""

	model_config = ConfigDict(frozen=True, extra="forbid")

	pv_rand_per_watt: float = Field(default=defaults.PV_COST_RAND_PER_WATT, ge=0)
	pv_lifetime_years: float = Field(default=defaults.PV_LIFETIME_YEARS, gt=0)
	battery_rand_per_watt_hour: float = Field(
		default=defaults.BATTERY_COST_RAND_PER_WATT_HOUR, ge=0
	)
	battery_lifetime_years: float = Field(default=defaults.BATTERY_LIFETIME_YEARS, gt=0)
	cable_lifetime_years: float = Field(default=defaults.CABLE_LIFETIME_YEARS, gt=0)
	discount_rate: float = Field(default=defaults.DISCOUNT_RATE, ge=0)

	def capital_recovery_factor(self, lifetime_years):
		# the share of the purchase price to set aside each year so it is paid off, with interest, over the lifetime
		if self.discount_rate == 0:
			return 1.0 / lifetime_years

		growth = (1.0 + self.discount_rate) ** lifetime_years

		return self.discount_rate * growth / (growth - 1.0)

	def pv_rand_per_watt_per_year(self):
		# yearly cost of one watt of panel

		return self.pv_rand_per_watt * self.capital_recovery_factor(self.pv_lifetime_years)

	def battery_rand_per_watt_hour_per_year(self):
		# yearly cost of one watt-hour of battery

		return self.battery_rand_per_watt_hour * self.capital_recovery_factor(
			self.battery_lifetime_years
		)

	def cable_rand_per_year(self, purchase_rand):
		# yearly cost of a purchased amount of cable, spread over the cable lifetime

		return purchase_rand * self.capital_recovery_factor(self.cable_lifetime_years)
