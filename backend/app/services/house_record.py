"""One house as the web page sends it: a label, a place and, if known, a cohort name (T28)."""

from pydantic import BaseModel, ConfigDict, Field


class HouseRecord(BaseModel):
	"""Plain settings with checked ranges, so a typo is reported at the door and not deep in the engine."""

	model_config = ConfigDict(frozen=True, extra="forbid", str_strip_whitespace=True)

	label: str = Field(min_length=1)
	latitude: float = Field(ge=-90, le=90)
	longitude: float = Field(ge=-180, le=180)
	cohort: str | None = None
