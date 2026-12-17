"""Runs one whole study from settings to answer: layouts, sizing, cable, hour-by-hour check, summary (T27e, D18)."""

from backend.app import defaults
from backend.app.engine.cancel_token import NEVER_CANCELLED
from backend.app.engine.study_outcome import StudyOutcome
from backend.app.engine.study_plan import StudyPlan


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
		plan = self.plan(inputs, layout_requests, token)
		sample = inputs.population.select_sample(self._sample_size, inputs.settings.seed)
		check = self.check_houses(inputs, plan, sample, token)
		token.raise_if_cancelled()
		summary = self._summary_builder.build(
			inputs, plan.profiles, plan.ranking, plan.topology, check
		)

		return StudyOutcome(summary, plan.ranking, check, sample)

	def plan(self, inputs, layout_requests, token=NEVER_CANCELLED):
		# the expensive part: size every layout and pick the best; done once however many houses are recorded
		token.raise_if_cancelled()
		profiles = inputs.cohort_profiles()
		layouts = self._factory.build_all(layout_requests, inputs.locations)
		ranking = self._stage.run(inputs, profiles, layouts, token)
		token.raise_if_cancelled()
		best = ranking.best()

		return StudyPlan(profiles, ranking, best, self._chosen_topology(layouts, best))

	def check_houses(self, inputs, plan, recorded_houses, token=NEVER_CANCELLED):
		# simulate every hour of the village on the planned layout, recording the hours of the given houses
		if not plan.has_layout():
			return None

		return self._check.run(
			inputs, plan.profiles, plan.best, plan.topology, recorded_houses, token
		)

	def _chosen_topology(self, layouts, best):
		# the best layout laid with the cable the selector chose; None when no layout could be built
		if best is None:
			return None

		return layouts[best.name].with_uniform_cable(best.chosen_cable_name(), self._catalogue)
