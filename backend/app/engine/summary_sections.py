"""The numbers of a finished study, arranged as plain dictionaries and lists (T27e, D18)."""

from backend.app.engine import units


class SummarySections:
	"""Reads results; it never calculates new engineering numbers, only arranges them. No numpy values leave it."""

	def build(self, inputs, profiles, ranking, check):
		# check is None when no layout could be built
		return {
			"community": self._community(inputs),
			"cost": self._cost(ranking),
			"layouts": self._layouts(ranking),
			"sizing": self._sizing(profiles, ranking.best()),
			"check": self._check(inputs, check),
		}

	@staticmethod
	def _community(inputs):
		# who was studied and where the sun numbers came from, so calculated sun is never passed off as measured
		settings = inputs.settings

		return {
			"name": settings.community_name,
			"house_count": int(inputs.population.count),
			"day_count": int(settings.day_count),
			"seed": int(settings.seed),
			"solar_source": inputs.solar_label,
			"allowed_unmet_fraction": float(settings.allowed_unmet_demand_fraction),
		}

	@staticmethod
	def _cost(ranking):
		# yearly costs of the village standing alone and of the best layout
		best = ranking.best()
		standalone = float(ranking.standalone_rand_per_year)
		saving = ranking.saving_rand_per_year()

		return {
			"standalone_rand_per_year": standalone,
			"best_layout": None if best is None else best.name,
			"best_total_rand_per_year": None if best is None else float(best.total_rand_per_year()),
			"saving_rand_per_year": None if saving is None else float(saving),
			"saving_share": None
			if saving is None or standalone <= 0
			else float(saving / standalone),
			"linking_pays": bool(ranking.linking_pays()),
		}

	@staticmethod
	def _layouts(ranking):
		# every layout, buildable ones cheapest first, then the ones no cable can serve
		return [
			{
				"name": layout.name,
				"buildable": bool(layout.is_feasible()),
				"cable": layout.chosen_cable_name(),
				"equipment_rand_per_year": float(layout.equipment_rand_per_year),
				"cable_rand_per_year": float(layout.cable_rand_per_year),
				"total_rand_per_year": float(layout.total_rand_per_year())
				if layout.is_feasible()
				else None,
				"failure_reasons": layout.failure_reasons(),
			}
			for layout in ranking.ranked() + ranking.unbuildable()
		]

	@staticmethod
	def _sizing(profiles, best):
		# the panel and battery of one house of each cohort, linked against standing alone
		if best is None:
			return []

		sizing = best.sizing

		return [
			{
				"cohort": name,
				"house_count": int(profiles.house_counts[column]),
				"standalone_panel_watts": float(sizing.standalone_panel_watts[column]),
				"standalone_battery_watt_hours": float(
					sizing.standalone_battery_watt_hours[column]
				),
				"linked_panel_watts": float(sizing.linked_panel_watts[column]),
				"linked_battery_watt_hours": float(sizing.linked_battery_watt_hours[column]),
			}
			for column, name in enumerate(profiles.names)
		]

	@staticmethod
	def _check(inputs, check):
		# the hour-by-hour check of the best layout; nothing when there was no layout to check
		if check is None:
			return None

		result = check.study_result

		return {
			"houses_meeting_target": check.houses_meeting_target(),
			"house_count": int(inputs.population.count),
			"unmet_fraction_by_cohort": check.unmet_fraction_by_cohort(),
			"cohorts_meeting_target": check.cohorts_meeting_target(),
			"houses_worse_off": check.harm_report().worse_off_count(),
			"unmet_kwh": units.watt_hours_to_kilowatt_hours(float(result.unmet_watt_hours.sum())),
			"standalone_unmet_kwh": units.watt_hours_to_kilowatt_hours(
				float(result.standalone_unmet_watt_hours.sum())
			),
			"energy_sold_kwh": units.watt_hours_to_kilowatt_hours(check.energy_sold_watt_hours()),
			"cable_loss_kwh": units.watt_hours_to_kilowatt_hours(check.cable_loss_watt_hours()),
			"balance_error_wh": check.balance_error_watt_hours(),
		}
