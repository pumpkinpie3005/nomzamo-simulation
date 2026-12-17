"""Checks how the pipeline hands things on: the cable given to the check, and saving the answer."""

from backend.app.db.run_record import RunRecord
from backend.app.db.sqlite_result_repository import SqliteResultRepository
from backend.app.engine.cable_catalogue import CableCatalogue
from backend.tests.pipeline_examples import REQUESTS, pipeline, study


def test_the_answer_can_be_saved_and_read_back_from_the_run_history(tmp_path):
	outcome = pipeline().run(study(), REQUESTS)
	repository = SqliteResultRepository(tmp_path / "history.db")
	saved = repository.save(
		RunRecord(
			project="Nomzamo",
			name="end to end",
			settings={"layouts": [request.model_dump(mode="json") for request in REQUESTS]},
			summary=outcome.summary.to_dict(),
			software_version="0.1.0",
		)
	)

	assert repository.load(saved.run_id).summary == outcome.summary.to_dict()


class RecordingCheck:
	"""Stands in for the hour-by-hour check and remembers the network it was given."""

	def run(self, inputs, profiles, layout_cost, topology, recorded, token):
		self.topology = topology
		self.layout_cost = layout_cost

		return


def test_the_check_is_given_the_best_layout_laid_with_the_cable_the_selector_chose():
	recorder = RecordingCheck()
	outcome = pipeline(check=recorder).run(study(), REQUESTS)
	chosen = outcome.ranking.best().chosen_cable_name()
	catalogue = CableCatalogue.from_defaults()

	assert recorder.layout_cost is outcome.ranking.best()
	assert recorder.topology.segments.cable_indices().tolist() == [catalogue.index_of(chosen)] * 4
