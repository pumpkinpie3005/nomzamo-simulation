"""What one layout costs each year: the equipment it needs plus the cable it must be built with (T26)."""


class LayoutCost:
	"""Equipment from the linked sizing, cable from the selector. A layout no cable can serve has no total."""

	def __init__(self, name, linked_equipment_rand, cable_selection, cable_rand_per_year):
		# a layout with no passing cable keeps its reasons, so the engineer can see what to change
		self._name = name
		self._equipment = linked_equipment_rand
		self._selection = cable_selection
		self._cable_rand_per_year = cable_rand_per_year

		return

	@property
	def name(self):
		# the engineer's name for the layout

		return self._name

	@property
	def equipment_rand_per_year(self):
		# panels and batteries of the whole village when linked through this layout

		return self._equipment

	@property
	def cable_rand_per_year(self):
		# the chosen cable spread over its life; zero when no cable passed

		return self._cable_rand_per_year

	def is_feasible(self):
		# true when some cable keeps the network inside every limit

		return self._selection.has_choice()

	def total_rand_per_year(self):
		# equipment plus cable; infinite when the layout cannot be built, so it sorts last
		if not self.is_feasible():
			return float("inf")

		return self._equipment + self._cable_rand_per_year

	def chosen_cable_name(self):
		# the cable that won, or None when none passed

		return self._selection.chosen.cable_name if self.is_feasible() else None

	def failure_reasons(self):
		# why the cheapest cable failed, for a layout that cannot be built

		return [] if self.is_feasible() else self._selection.cheapest_failure_reasons()
