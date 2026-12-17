"""One saved run of the simulator: what was asked, what came back, and which software gave the answer (G1)."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class RunRecord(BaseModel):
	"""Settings and summary are plain dictionaries of text, numbers, lists and dictionaries, so they can be stored as JSON."""

	model_config = ConfigDict(frozen=True, extra="forbid")

	project: str
	name: str
	settings: dict
	summary: dict
	software_version: str
	run_id: str | None = Field(default=None)
	created_at: datetime | None = Field(default=None)

	@field_validator("project", "name", "software_version")
	@classmethod
	def _not_blank(cls, value):
		# an empty project or name could not be told apart on the Past runs page
		if not value.strip():
			raise ValueError("This text cannot be blank.")

		return value.strip()

	def with_identity(self, run_id, created_at):
		# the same run once the repository has given it an id and a date; this record is not changed

		return self.model_copy(update={"run_id": run_id, "created_at": created_at})

	def renamed(self, new_name):
		# the same run under a new name, checked in the same way as any name

		return RunRecord(**{**self.model_dump(), "name": new_name})
