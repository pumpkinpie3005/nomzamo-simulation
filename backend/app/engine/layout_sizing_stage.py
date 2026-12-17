"""The sizing and layout step of a study: size, choose cables and rank the layouts you supplied (T27c, D15)."""

from backend.app.engine.cancel_token import NEVER_CANCELLED


class LayoutSizingStage:
	"""A thin step. It picks the cable check hours, then hands everything to the comparer."""

	def __init__(self, comparer, check_hours):
		# both are given, so either can be replaced in a test or by a better version later
		self._comparer = comparer
		self._check_hours = check_hours

		return

	def run(self, inputs, profiles, layouts, token=NEVER_CANCELLED):
		# layouts is a dictionary of name to topology; profiles are the mean houses of the populated cohorts
		house_power = self._check_hours.pick(inputs)

		return self._comparer.compare(
			layouts,
			profiles.demand_watt_hours,
			profiles.solar_factors,
			profiles.house_counts,
			house_power,
			inputs.settings.allowed_unmet_demand_fraction,
			token,
		)
