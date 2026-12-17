"""The outcome of looking for the cheapest cable that works: the winner, and why the cheaper ones lost (T25)."""


class CableSelection:
	"""Trials in the order they were made, cheapest cable first. A winner is always the last trial."""

	def __init__(self, trials):
		# the search stops at the first cable that passes, so only the last trial can be a pass
		self._trials = tuple(trials)

		return

	def has_choice(self):
		# false when even the strongest cable in the catalogue failed

		return bool(self._trials) and self._trials[-1].passed()

	@property
	def chosen(self):
		# the cheapest cable that passed, or None when none did

		return self._trials[-1] if self.has_choice() else None

	def rejected(self):
		# the cables that failed, with their reasons; when nothing passed this is every cable tried

		return [trial for trial in self._trials if not trial.passed()]

	def cheapest_failure_reasons(self):
		# why the cheapest cable fails, which tells the engineer what to fix first

		return self._trials[0].reasons() if self._trials else []
