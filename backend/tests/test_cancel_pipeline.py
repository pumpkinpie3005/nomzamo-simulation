"""Checks that the study pipeline looks at the cancel token between its stages."""

import pytest

from backend.app.engine.cancel_token import CancelToken, StudyCancelled
from backend.tests.pipeline_examples import REQUESTS, pipeline, study


def cancelled():
	token = CancelToken()
	token.cancel()

	return token


def test_a_cancelled_pipeline_stops_before_any_work_and_after_each_stage():
	with pytest.raises(StudyCancelled):
		pipeline().run(study(), REQUESTS, cancelled())


def test_cancelling_after_sizing_stops_before_the_hour_by_hour_check():
	token = CancelToken()

	class Check:
		ran = False

		def run(self, *arguments):
			Check.ran = True

	built = pipeline(check=Check())
	real_stage = built._stage

	class CancellingStage:
		def run(self, inputs, profiles, layouts, given):
			ranking = real_stage.run(inputs, profiles, layouts, given)
			token.cancel()

			return ranking

	built._stage = CancellingStage()
	with pytest.raises(StudyCancelled):
		built.run(study(), REQUESTS, token)

	assert Check.ran is False


def test_a_study_cancelled_before_it_starts_builds_nothing():
	built = pipeline()

	class Factory:
		called = False

		def build_all(self, *arguments):
			Factory.called = True

	built._factory = Factory()
	with pytest.raises(StudyCancelled):
		built.run(study(), REQUESTS, cancelled())

	assert Factory.called is False


def test_cancelling_during_the_hour_by_hour_check_stops_before_the_summary():
	token = CancelToken()

	class Check:
		def run(self, *arguments):
			token.cancel()

	class Summary:
		called = False

		def build(self, *arguments):
			Summary.called = True

	built = pipeline(check=Check())
	built._summary_builder = Summary()
	with pytest.raises(StudyCancelled):
		built.run(study(), REQUESTS, token)

	assert Summary.called is False
