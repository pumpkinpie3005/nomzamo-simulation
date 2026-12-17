"""Builds the zip of every house's hours for a saved run by repeating the run from its saved settings (F1)."""

from pathlib import Path

from backend.app import defaults
from backend.app.services.study_request import StudyRequest


class HouseCsvService:
	"""The same idea as the Excel report: the record keeps the settings and seed, so the hours come back the same."""

	def __init__(
		self, repository, input_factory, pipeline_factory, exporter, folder=defaults.REPORT_FOLDER
	):
		# every collaborator is given, so each can be replaced in a test
		self._repository = repository
		self._input_factory = input_factory
		self._pipeline_factory = pipeline_factory
		self._exporter = exporter
		self._folder = Path(folder)

		return

	def zip_path(self, run_id):
		# the file of a saved run; an unknown run is an error before any path is made
		self._repository.load(run_id)

		return self._folder / f"{run_id}-houses.zip"

	def build(self, run_id, job):
		# the job carries progress lines for the web page; the run id is returned when the file is written
		record = self._repository.load(run_id)
		request = StudyRequest.from_record(record)
		job.say("Repeating the study from its saved settings.")
		inputs = self._input_factory.build(request)
		pipeline = self._pipeline_factory.build(request.costs, request.bus_voltage_volts)
		self._folder.mkdir(parents=True, exist_ok=True)
		job.say("Writing one CSV file for every house.")
		self._exporter.write(
			self.zip_path(run_id), pipeline, inputs, request.layouts, job.cancel_token
		)

		return run_id
