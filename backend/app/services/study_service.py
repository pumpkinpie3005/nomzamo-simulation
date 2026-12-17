"""Runs one requested study and saves the answer in the run history (T28, D19)."""

from backend.app import defaults
from backend.app.db.run_record import RunRecord


class StudyService:
	"""Lives outside the engine, because it knows about the run history. The engine knows nothing of it."""

	def __init__(
		self,
		repository,
		input_factory,
		pipeline_factory,
		software_version=defaults.SOFTWARE_VERSION,
	):
		# every collaborator is given, so each can be replaced in a test
		self._repository = repository
		self._input_factory = input_factory
		self._pipeline_factory = pipeline_factory
		self._software_version = software_version

		return

	def run(self, request, job):
		# the job carries progress lines for the web page; the id of the saved run is returned
		job.cancel_token.raise_if_cancelled()
		job.say("Building the village.")
		inputs = self._input_factory.build(request)
		pipeline = self._pipeline_factory.build(request.costs, request.bus_voltage_volts)
		job.say("Running the study: sizing, cables and the hour-by-hour check.")
		outcome = pipeline.run(inputs, request.layouts, job.cancel_token)
		job.cancel_token.raise_if_cancelled()  # a stop asked for late still saves nothing
		job.say("Saving the answer.")

		return self._repository.save(self._record(request, outcome)).run_id

	def _record(self, request, outcome):
		# the whole request is saved, so the run can be repeated from its record (G1)
		return RunRecord(
			project=request.project,
			name=request.run_name,
			settings=request.model_dump(mode="json", exclude={"project", "run_name"}),
			summary=outcome.summary.to_dict(),
			software_version=self._software_version,
		)
