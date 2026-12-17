"""What one run of the pipeline gives back: the summary to show and save, and the results behind it (T27e)."""


class StudyOutcome:
	"""The summary is plain data; the ranking and the check stay in memory for the Excel report."""

	def __init__(self, summary, ranking, check, sampled_houses):
		# check is None when no layout could be built; sampled_houses are the houses whose hours were recorded
		self._summary = summary
		self._ranking = ranking
		self._check = check
		self._sampled_houses = tuple(int(house) for house in sampled_houses)

		return

	@property
	def summary(self):
		# the headline, warnings and numbers

		return self._summary

	@property
	def ranking(self):
		# every layout with its costs

		return self._ranking

	@property
	def check(self):
		# the hour-by-hour check of the best layout, or None when nothing could be built

		return self._check

	@property
	def sampled_houses(self):
		# the house numbers whose hours were recorded, in order

		return self._sampled_houses
