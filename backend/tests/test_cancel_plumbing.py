"""Checks that every long step of a study looks at the cancel token at its safe points and stops there."""

import pytest

from backend.app.engine.cancel_token import CancelToken, StudyCancelled
from backend.app.engine.hour_chunker import HourChunker
from backend.app.engine.layout_sizing_stage import LayoutSizingStage
from backend.tests.pipeline_examples import study
from backend.tests.test_community_study import DEMAND, SUN, WALLETS
from backend.tests.test_community_study import study as community_study
from backend.tests.test_sized_study_check import check
from backend.tests.two_house_layouts import DEMAND as TWO_DEMAND
from backend.tests.two_house_layouts import HOUSE_POWER, comparer, star
from backend.tests.two_house_layouts import SUN as TWO_SUN


def cancelled():
	token = CancelToken()
	token.cancel()

	return token


def test_the_hour_loop_stops_before_the_next_chunk_of_days():
	token = CancelToken()
	seen = []

	def chunks():
		for pair in HourChunker(2).split(DEMAND, SUN):
			seen.append(pair)
			yield pair
			token.cancel()  # asked to stop while the first chunk is being worked on

	with pytest.raises(StudyCancelled):
		community_study().run_in_chunks(chunks(), 4, WALLETS, token=token)

	assert (
		len(seen) == 2
	)  # the second chunk was fetched, then the check stopped before it was simulated


def test_an_uncancelled_token_changes_nothing():
	plain = community_study().run_in_chunks(HourChunker(2).split(DEMAND, SUN), 4, WALLETS)
	with_token = community_study().run_in_chunks(
		HourChunker(2).split(DEMAND, SUN), 4, WALLETS, token=CancelToken()
	)

	assert plain.unmet_watt_hours.tolist() == with_token.unmet_watt_hours.tolist()


def test_the_layout_comparer_stops_before_the_next_layout(monkeypatch):
	token = CancelToken()
	made = comparer()
	real = made._evaluate
	calls = []

	def evaluate_then_cancel(*arguments):
		calls.append(arguments[0])
		token.cancel()

		return real(*arguments)

	monkeypatch.setattr(made, "_evaluate", evaluate_then_cancel)
	with pytest.raises(StudyCancelled):
		made.compare(
			{"a": star(10.0), "b": star(20.0)}, TWO_DEMAND, TWO_SUN, [1, 1], HOUSE_POWER, 0.0, token
		)

	assert calls == ["a"]


def test_the_sizing_stage_hands_the_token_to_the_comparer():
	class Recorder:
		def compare(self, *arguments):
			self.last = arguments[-1]

	class Hours:
		def pick(self, inputs):
			return None

	token = CancelToken()
	recorder = Recorder()
	LayoutSizingStage(recorder, Hours()).run(study(), study().cohort_profiles(), {}, token)

	assert recorder.last is token


def test_the_sized_check_hands_the_token_to_the_hour_loop():
	with pytest.raises(StudyCancelled):
		check([10.0, 10.0], token=cancelled())
