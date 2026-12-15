"""One cohort: a share of the village whose houses all have the same PV and battery."""

from pydantic import BaseModel, ConfigDict, Field

from backend.app import defaults


class CohortSpecification(BaseModel):
	"""Says "20% of houses have this PV and battery". The population builder turns it into houses."""

	# frozen so a study cannot be changed after it starts; extra=forbid so typos are reported
	model_config = ConfigDict(frozen=True, extra="forbid", str_strip_whitespace=True)

	name: str = Field(min_length=1)
	share_percent: float = Field(gt=0, le=100)
	pv_rated_peak_watts: float = Field(ge=0)
	battery_capacity_watt_hours: float = Field(ge=0)
	fridge_ownership_percent: float = Field(
		default=defaults.DEFAULT_FRIDGE_OWNERSHIP_PERCENT, ge=0, le=100
	)
	tv_ownership_percent: float = Field(default=defaults.DEFAULT_TV_OWNERSHIP_PERCENT, ge=0, le=100)
