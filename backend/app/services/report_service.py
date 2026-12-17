"""Builds the Excel report of a saved run by repeating the run from its saved settings (T29, D20)."""

from pathlib import Path

from backend.app import defaults
from backend.app.services.study_request import StudyRequest


class ReportService:
	"""The record keeps the settings and the seed, so the same study gives the same hours again."""

	def __init__(
		self, repository, input_factory, pipeline_factory, writer, folder=defaults.REPORT_FOLDER
	):
		# every collaborator is given, so each can be replaced in a test
		self._repository = repository
		self._input_factory = input_factory
		self._pipeline_factory = pipeline_factory
		self._writer = writer
		self._folder = Path(folder)

		return

	def report_path(self, run_id):
		# the file of a saved run; an unknown run is an error before any path is made
		self._repository.load(run_id)

		return self._folder / f"{run_id}.xlsx"

	def build(self, run_id, job):
		# the job carries progress lines for the web page; the run id is returned when the file is written
		record = self._repository.load(run_id)
		job.say("Repeating the study from its saved settings.")
		request = StudyRequest.model_validate(
			{**record.settings, "project": record.project, "run_name": record.name}
		)
		inputs = self._input_factory.build(request)
		outcome = self._pipeline_factory.build(request.costs).run(
			inputs, request.layouts, job.cancel_token
		)
		job.cancel_token.raise_if_cancelled()  # a stop asked for late writes no file
		job.say("Writing the Excel file.")
		self._folder.mkdir(parents=True, exist_ok=True)
		created_text = record.created_at.date().isoformat()
		self._writer.write(
			self.report_path(run_id),
			request,
			outcome,
			record.software_version,
			created_text,
			inputs.time_axis,
		)

		return run_id
