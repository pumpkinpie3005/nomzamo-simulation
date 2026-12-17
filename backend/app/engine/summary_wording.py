"""The sentences of a finished study: the headline and the warnings (T27e, D18)."""


class SummaryWording:
	"""Words what the results say, in plain English. It reads results and never changes them."""

	@staticmethod
	def headline(ranking):
		# one sentence: does linking pay, with which layout, and what it saves
		best = ranking.best()
		if best is None:
			return "None of the layouts you gave can be built with the cables in the catalogue."

		total = best.total_rand_per_year()
		standalone = ranking.standalone_rand_per_year
		if ranking.linking_pays():
			saving = standalone - total

			return (
				f"Linking the houses with the {best.name} layout and {best.chosen_cable_name()} cable costs "
				f"R{total:,.0f} a year against R{standalone:,.0f} for upgrading each house on its own: "
				f"a saving of R{saving:,.0f} a year ({saving / standalone:.0%})."
			)

		return (
			f"Linking does not pay: the best layout ({best.name}, {best.chosen_cable_name()} cable) costs "
			f"R{total:,.0f} a year against R{standalone:,.0f} for upgrading each house on its own."
		)

	def warnings(self, inputs, ranking, best_topology, check):
		# things to look at before trusting the answer, each one sentence
		warnings = [
			f"The layout '{layout.name}' cannot be built with any cable in the catalogue."
			for layout in ranking.unbuildable()
		]
		warnings += [
			f"The cohort '{name}' has no houses after rounding, so it was left out."
			for name in inputs.population.cohort_names_without_houses()
		]
		if best_topology is not None and not best_topology.is_exact:
			warnings.append(
				f"The best layout is an approximation: {best_topology.approximation_note}"
			)

		return warnings + self._check_warnings(inputs, check)

	@staticmethod
	def _check_warnings(inputs, check):
		# what the hour-by-hour check found wrong with the sized village
		if check is None:
			return []

		allowed = inputs.settings.allowed_unmet_demand_fraction
		shares = check.unmet_fraction_by_cohort()
		warnings = [
			f"The cohort '{name}' leaves {shares[name]:.1%} of its demand unmet; the allowed share is {allowed:.1%}."
			for name, meets in check.cohorts_meeting_target().items()
			if not meets
		]
		missing = inputs.population.count - check.houses_meeting_target()
		if missing:
			warnings.append(
				f"{missing} of {inputs.population.count} houses miss the allowed share of unmet demand."
			)

		harmed = check.harm_report().worse_off_count()
		if harmed:
			verb = "house is" if harmed == 1 else "houses are"
			warnings.append(f"{harmed} {verb} worse off than if they stood alone.")

		return warnings
