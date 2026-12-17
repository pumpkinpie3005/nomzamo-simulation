"""A test client for the API with a temporary run history and a fast fake study service."""

from fastapi.testclient import TestClient

from backend.app.api.main import create_app
from backend.app.db.run_record import RunRecord
from backend.app.db.sqlite_result_repository import SqliteResultRepository
from backend.app.services.job_runner import JobRunner

WAIT = 10.0  # seconds a test waits for a job


class FakeService:
	"""Saves a tiny run straight away, or fails when asked to, so API tests need no real study."""

	def __init__(self, repository, fail=False):
		self._repository = repository
		self._fail = fail

	def run(self, request, job):
		job.say("Pretending to work.")
		if self._fail:
			raise ValueError("the study could not be run")

		record = RunRecord(
			project=request.project,
			name=request.run_name,
			settings={"houses": len(request.houses)},
			summary={"headline": "A fake answer."},
			software_version="test",
		)

		return self._repository.save(record).run_id


def make_client(tmp_path, service_builder=None, fail=False, report_builder=None, csv_builder=None):
	# service_builder takes the repository and returns the service; the default is the fast fake.
	# Returns the client, the repository behind it and the runner, so tests can look behind the API
	repository = SqliteResultRepository(tmp_path / "history.db")
	runner = JobRunner()
	service = service_builder(repository) if service_builder else FakeService(repository, fail)
	reports = report_builder(repository) if report_builder else None
	house_files = csv_builder(repository) if csv_builder else None
	app = create_app(
		repository, runner, service, report_service=reports, house_csv_service=house_files
	)

	return TestClient(app), repository, runner


def save_run(repository, name="run", project="Nomzamo"):
	# one saved run, for the history routes
	record = RunRecord(
		project=project,
		name=name,
		settings={},
		summary={"headline": f"{name} headline"},
		software_version="test",
	)

	return repository.save(record)
