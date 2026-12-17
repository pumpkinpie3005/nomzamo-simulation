"""Puts the numbers and the sentences of a finished study together into a StudySummary (T27e, D18)."""

from backend.app.engine.study_summary import StudySummary
from backend.app.engine.summary_sections import SummarySections
from backend.app.engine.summary_wording import SummaryWording


class StudySummaryBuilder:
	"""A thin coordinator: the numbers come from one class, the sentences from another."""

	def __init__(self, sections=None, wording=None):
		# both parts can be replaced in a test
		self._sections = sections or SummarySections()
		self._wording = wording or SummaryWording()

		return

	def build(self, inputs, profiles, ranking, best_topology, check):
		# best_topology carries the chosen cable and says whether the flows are exact; check is None with no layout
		sections = self._sections.build(inputs, profiles, ranking, check)

		return StudySummary(
			sections,
			self._wording.headline(ranking),
			self._wording.warnings(inputs, ranking, best_topology, check),
		)
