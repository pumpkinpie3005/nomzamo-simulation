"""Runs one whole study from settings to answer: layouts, sizing, cable, hour-by-hour check, summary (T27e, D18)."""

from backend.app import defaults
from backend.app.engine.cancel_token import NEVER_CANCELLED
from backend.app.engine.study_outcome import StudyOutcome


class StudyPipeline:
	"""A thin coordinator. Every step is done by a class that owns it; this class only calls them in order."""

	def __init__(
		self,
		layout_factory,
		sizing_stage,
		sized_check,
		summary_builder,
		catalogue,
		sample_size=defaults.HOURLY_SAMPLE_HOUSES,
	):
		# the parts are given, so a test or a later version can swap any of them
		self._factory = layout_factory
		self._stage = sizing_stage
		self._check = sized_check
		self._summary_builder = summary_builder
		self._catalogue = catalogue
		self._sample_size = sample_size

		return

	def run(self, inputs, layout_requests, token=NEVER_CANCELLED):
		# the cohort mean houses size the equipment; the full village is then simulated on the best layout
		token.raise_if_cancelled()
		profiles = inputs.cohort_profiles()
		layouts = self._factory.build_all(layout_requests, inputs.locations)
		ranking = self._stage.run(inputs, profiles, layouts, token)
		token.raise_if_cancelled()
		best = ranking.best()
		sample = inputs.population.select_sample(self._sample_size, inputs.settings.seed)
		topology = self._chosen_topology(layouts, best)
		check = (
			None
			if best is None
			else self._check.run(inputs, profiles, best, topology, sample, token)
		)
		token.raise_if_cancelled()
		summary = self._summary_builder.build(inputs, profiles, ranking, topology, check)

		return StudyOutcome(summary, ranking, check, sample)

	def _chosen_topology(self, layouts, best):
		# the best layout laid with the cable the selector chose; None when no layout could be built
		if best is None:
			return None

		return layouts[best.name].with_uniform_cable(best.chosen_cable_name(), self._catalogue)
