"""What a study decides before any hour is simulated: the cohort profiles, the ranking and the chosen layout."""


class StudyPlan:
	"""Kept apart from the hour-by-hour check so the check can be repeated for different houses without sizing again."""

	def __init__(self, profiles, ranking, best, topology):
		# best and topology are None when no layout could be built
		self.profiles = profiles
		self.ranking = ranking
		self.best = best
		self.topology = topology

		return

	def has_layout(self):
		# false when every layout failed its electrical limits, so there is nothing to simulate

		return self.best is not None
