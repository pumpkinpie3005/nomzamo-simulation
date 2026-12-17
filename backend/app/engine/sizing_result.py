"""The answer of one sizing: how big the equipment is and what it costs each year."""


class SizingResult:
	"""Sizes are for one house of a cohort. The cost is per house per year, in rand."""

	def __init__(self, panel_watts, battery_watt_hours, annual_cost_rand, unmet_fraction):
		# unmet_fraction is the share of demand the sized equipment leaves unserved
		self._panel_watts = float(panel_watts)
		self._battery_watt_hours = float(battery_watt_hours)
		self._annual_cost_rand = float(annual_cost_rand)
		self._unmet_fraction = float(unmet_fraction)

		return

	@property
	def panel_watts(self):
		# peak watts of panel for one house

		return self._panel_watts

	@property
	def battery_watt_hours(self):
		# watt-hours of battery for one house

		return self._battery_watt_hours

	@property
	def annual_cost_rand(self):
		# yearly cost of that panel and battery for one house

		return self._annual_cost_rand

	@property
	def unmet_fraction(self):
		# share of demand that stays unserved

		return self._unmet_fraction

	def cost_for_houses_rand(self, house_count):
		# the yearly cost of giving every house in a cohort this equipment

		return self._annual_cost_rand * house_count
