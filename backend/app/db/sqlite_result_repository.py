"""The run history in one SQLite file (G2). A hosted database can replace it without touching the engine."""

import json
import uuid
from datetime import UTC, datetime

from sqlmodel import Session, SQLModel, create_engine, func, select

from backend.app.db.result_repository import ResultRepository
from backend.app.db.run_not_found_error import RunNotFoundError
from backend.app.db.run_record import RunRecord
from backend.app.db.run_row import RunRow


class SqliteResultRepository(ResultRepository):
	"""Each call opens its own short session, so nothing is held between calls."""

	def __init__(self, database_path, clock=None):
		# the clock can be replaced in tests; by default runs are dated in UTC
		self._engine = create_engine(f"sqlite:///{database_path}")
		self._clock = clock or (lambda: datetime.now(UTC))
		SQLModel.metadata.create_all(self._engine)

		return

	def save(self, record):
		# the repository, not the caller, decides the id and the date, so two runs can never share an id
		saved = record.with_identity(uuid.uuid4().hex, self._clock())
		with Session(self._engine) as session:
			session.add(self._to_row(saved))
			session.commit()

		return saved

	def load(self, run_id):
		# a missing run is an error, never an empty answer
		with Session(self._engine) as session:
			row = session.get(RunRow, run_id)
			if row is None:
				raise RunNotFoundError(run_id)

			return self._to_record(row)

	def list_runs(self, project):
		# newest first, which is the order the Past runs page shows
		with Session(self._engine) as session:
			query = (
				select(RunRow).where(RunRow.project == project).order_by(RunRow.created_at.desc())
			)

			return [self._to_record(row) for row in session.exec(query)]

	def list_projects(self):
		# one grouped query, so the cost does not grow with the number of runs read into Python
		with Session(self._engine) as session:
			query = (
				select(RunRow.project, func.count())
				.group_by(RunRow.project)
				.order_by(RunRow.project)
			)

			return [(project, count) for project, count in session.exec(query)]

	def rename(self, run_id, new_name):
		# the new name is checked by the record, so a blank name never reaches the database
		with Session(self._engine) as session:
			row = session.get(RunRow, run_id)
			if row is None:
				raise RunNotFoundError(run_id)

			row.name = self._to_record(row).renamed(new_name).name
			session.add(row)
			session.commit()

			return self._to_record(row)

	def delete(self, run_id):
		# only this run goes
		with Session(self._engine) as session:
			row = session.get(RunRow, run_id)
			if row is None:
				raise RunNotFoundError(run_id)

			session.delete(row)
			session.commit()

		return

	def _to_row(self, record):
		# NaN and numpy numbers are refused here, with a message, rather than stored as broken JSON
		return RunRow(
			run_id=record.run_id,
			project=record.project,
			name=record.name,
			created_at=record.created_at,
			software_version=record.software_version,
			settings_json=self._dump(record.settings, "settings"),
			summary_json=self._dump(record.summary, "summary"),
		)

	def _to_record(self, row):
		# the other way: JSON text back to dictionaries
		return RunRecord(
			run_id=row.run_id,
			project=row.project,
			name=row.name,
			created_at=row.created_at,
			software_version=row.software_version,
			settings=json.loads(row.settings_json),
			summary=json.loads(row.summary_json),
		)

	def _dump(self, value, what):
		# plain numbers, text, lists and dictionaries only
		try:
			return json.dumps(value, allow_nan=False)
		except (TypeError, ValueError) as problem:
			raise ValueError(
				f"The run {what} can only hold plain numbers, text, lists and dictionaries: {problem}"
			) from problem
