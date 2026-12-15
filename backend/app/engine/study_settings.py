"""Everything the user chooses for one study. Validated once, then never changed."""

import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from backend.app import defaults
from backend.app.engine.cohort_specification import CohortSpecification
from backend.app.engine.tariff_settings import TariffSettings
from backend.app.engine.time_axis import TimeAxis


class StudySettings(BaseModel):
	"""The settings for one study of one community: who lives there, prices, period and sliders."""

	model_config = ConfigDict(frozen=True, extra="forbid", str_strip_whitespace=True)

	community_name: str = Field(min_length=1)
	house_count: int = Field(ge=1)
	cohorts: tuple[CohortSpecification, ...] = Field(min_length=1)
	start_date: datetime.date
	day_count: int = Field(default=defaults.DEFAULT_SIMULATION_DAYS, ge=1)
	time_zone_name: str = defaults.TIME_ZONE_NAME
	tariffs: TariffSettings = Field(default_factory=TariffSettings)
	seed: int = Field(default=defaults.DEFAULT_RANDOM_SEED, ge=0)
	allowed_unmet_demand_fraction: float = Field(
		default=defaults.ALLOWED_UNMET_DEMAND_FRACTION, ge=0, le=1
	)
	routine_diversity: float = Field(default=defaults.DEFAULT_ROUTINE_DIVERSITY, ge=0, le=1)
	load_size_diversity: float = Field(default=defaults.DEFAULT_LOAD_SIZE_DIVERSITY, ge=0, le=1)
	no_house_worse_off: bool = True  # assumption D7: on unless the user turns it off
	start_at_first_solar_hour: bool = defaults.START_AT_FIRST_SOLAR_HOUR

	@field_validator("time_zone_name")
	@classmethod
	def time_zone_must_exist(cls, name):
		# a typo here would otherwise fail much later, deep inside the time axis
		try:
			ZoneInfo(name)
		except (ZoneInfoNotFoundError, ValueError):
			raise ValueError(f"'{name}' is not a known time zone.") from None

		return name

	@model_validator(mode="after")
	def cohorts_must_be_named_once_and_cover_the_village(self):
		# names identify cohorts in reports, and shares must account for every house
		self._check_cohort_names()
		self._check_cohort_shares()

		return self

	def _check_cohort_names(self):
		# the first repeated name is enough to report
		seen = set()
		for cohort in self.cohorts:
			if cohort.name in seen:
				raise ValueError(
					f"Two cohorts are both called '{cohort.name}'. Give each cohort its own name."
				)
			seen.add(cohort.name)

		return

	def _check_cohort_shares(self):
		# shares are percentages of the village, so they must add up to the whole village
		total_percent = sum(cohort.share_percent for cohort in self.cohorts)
		if abs(total_percent - 100) > defaults.COHORT_SHARE_TOLERANCE_PERCENT:
			raise ValueError(
				f"Cohort shares add up to {total_percent:g}%, but they must add up to 100%."
			)

		return

	def time_axis(self):
		# the hours this study will simulate, in the community's local time

		return TimeAxis.for_days(self.start_date, self.day_count, self.time_zone_name)
