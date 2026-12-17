"""Checks that chunks cover every hour once, in order, without copying."""

import numpy as np
import pytest

from backend.app.engine.hour_chunker import HourChunker

DEMAND = np.arange(14.0).reshape(7, 2)
SUN = DEMAND + 100.0


def test_chunks_cover_every_hour_once_in_order_and_the_last_one_is_shorter():
	pieces = list(HourChunker(3).split(DEMAND, SUN))

	assert [piece[0].shape[0] for piece in pieces] == [3, 3, 1]
	assert np.concatenate([piece[0] for piece in pieces]).tolist() == DEMAND.tolist()
	assert np.concatenate([piece[1] for piece in pieces]).tolist() == SUN.tolist()


def test_a_chunk_longer_than_the_run_gives_one_piece():
	assert len(list(HourChunker(100).split(DEMAND, SUN))) == 1


def test_chunks_are_views_not_copies():
	first_demand, _ = next(iter(HourChunker(3).split(DEMAND, SUN)))

	assert np.shares_memory(first_demand, DEMAND)


def test_mismatched_hours_are_refused():
	with pytest.raises(ValueError, match="same hours"):
		list(HourChunker(3).split(DEMAND, SUN[:5]))


def test_a_chunk_of_no_hours_is_refused():
	with pytest.raises(ValueError, match="at least one hour"):
		HourChunker(0)


def test_the_default_chunk_is_a_week():
	assert len(list(HourChunker().split(np.zeros((24 * 15, 1)), np.zeros((24 * 15, 1))))) == 3
