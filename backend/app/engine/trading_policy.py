"""The interface for deciding how much each house may sell in an hour (D6)."""

from abc import ABC, abstractmethod


class TradingPolicy(ABC):
	"""Interchangeable rules. Each returns energy at the house terminals, one number per house."""

	@abstractmethod
	def sellable_watt_hours(
		self,
		spare_solar_watt_hours,
		own_discharge_watt_hours,
		battery_fleet,
		shadow_stored_watt_hours,
	):
		# spare solar is what is left after the house's own load; own discharge is what its battery
		# already gave this hour; the shadow stored energy is what the house would hold with no network

		raise NotImplementedError
