"""Layouts ordered by yearly cost, beside the cost of every house standing alone (T26)."""


class LayoutRanking:
	"""The answer to the central question: does linking beat upgrading each house, and which layout is best."""

	def __init__(self, standalone_rand_per_year, layout_costs):
		# layouts that cannot be built are kept apart, because they have no cost to rank
		self._standalone = standalone_rand_per_year
		buildable = [cost for cost in layout_costs if cost.is_feasible()]
		self._ranked = sorted(buildable, key=lambda cost: cost.total_rand_per_year())
		self._unbuildable = [cost for cost in layout_costs if not cost.is_feasible()]

		return

	@property
	def standalone_rand_per_year(self):
		# the village with every house sized on its own, no network at all

		return self._standalone

	def ranked(self):
		# buildable layouts, cheapest first

		return list(self._ranked)

	def unbuildable(self):
		# layouts no cable in the catalogue can serve

		return list(self._unbuildable)

	def best(self):
		# the cheapest buildable layout, or None when there is none

		return self._ranked[0] if self._ranked else None

	def linking_pays(self):
		# true when the best layout costs less each year than standing alone

		best = self.best()

		return best is not None and best.total_rand_per_year() < self._standalone

	def saving_rand_per_year(self):
		# what the best layout saves against standing alone; negative when linking costs more, None with no layout
		best = self.best()

		return None if best is None else self._standalone - best.total_rand_per_year()
