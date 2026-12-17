"""Everything the web page sends to start one study (T28, D19)."""

from pydantic import BaseModel, ConfigDict, Field, model_validator

from backend.app import defaults
from backend.app.engine.cost_assumptions import CostAssumptions
from backend.app.engine.house_locations import HouseLocations
from backend.app.engine.layout_request import LayoutRequest
from backend.app.engine.study_settings import StudySettings
from backend.app.services.house_record import HouseRecord


class StudyRequest(BaseModel):
	"""The settings, the houses, the layouts to compare and the costs. All are editable and all are saved with the run."""

	model_config = ConfigDict(frozen=True, extra="forbid", str_strip_whitespace=True)

	project: str = Field(min_length=1)
	run_name: str = Field(min_length=1)
	settings: StudySettings
	houses: tuple[HouseRecord, ...] = Field(min_length=1)
	layouts: tuple[LayoutRequest, ...] = Field(min_length=1)
	costs: CostAssumptions = Field(default_factory=CostAssumptions)
	bus_voltage_volts: float = Field(
		default=defaults.BUS_VOLTAGE_VOLTS, gt=0
	)  # the network's voltage; older saved runs get the default

	@model_validator(mode="after")
	def _houses_must_match_the_settings(self):
		# the settings say how many houses; the list must have exactly that many, or cohorts and places drift apart
		if len(self.houses) != self.settings.house_count:
			raise ValueError(
				f"The settings say {self.settings.house_count} houses but {len(self.houses)} were given."
			)

		given = {house.cohort is not None for house in self.houses}
		if len(given) != 1:
			raise ValueError("Give a cohort for every house or for none of them.")

		return self

	@classmethod
	def from_record(cls, record):
		# a saved run keeps its settings apart from the project and run name, so they are put back together
		return cls.model_validate(
			{**record.settings, "project": record.project, "run_name": record.name}
		)

	def house_locations(self):
		# the places in file order, with cohort names only when the page sent them
		cohorts = [house.cohort for house in self.houses] if self.houses[0].cohort else None

		return HouseLocations(
			[house.label for house in self.houses],
			[house.latitude for house in self.houses],
			[house.longitude for house in self.houses],
			cohorts,
		)
