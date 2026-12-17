"""The database table that holds one saved run. Only the SQLite repository knows about it."""

from datetime import datetime

from sqlmodel import Field, SQLModel


class RunRow(SQLModel, table=True):
	"""Settings and summary are kept as JSON text, so the table does not change when the settings do."""

	__tablename__ = "run"

	run_id: str = Field(primary_key=True)
	project: str = Field(index=True)
	name: str
	created_at: datetime
	software_version: str
	settings_json: str
	summary_json: str
