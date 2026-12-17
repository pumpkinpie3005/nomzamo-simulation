"""Checks the token that lets a study be stopped at a safe point."""

import threading

import pytest

from backend.app.engine.cancel_token import NEVER_CANCELLED, CancelToken, StudyCancelled


def test_a_new_token_is_not_cancelled_and_raise_does_nothing():
	token = CancelToken()
	token.raise_if_cancelled()

	assert token.is_cancelled is False


def test_after_cancel_the_token_says_so_and_raise_stops_the_study():
	token = CancelToken()
	token.cancel()

	assert token.is_cancelled is True
	with pytest.raises(StudyCancelled, match="The study was stopped."):
		token.raise_if_cancelled()


def test_cancelling_twice_is_harmless():
	token = CancelToken()
	token.cancel()
	token.cancel()

	assert token.is_cancelled


def test_a_cancel_from_another_thread_is_seen():
	token = CancelToken()
	worker = threading.Thread(target=token.cancel)
	worker.start()
	worker.join()

	assert token.is_cancelled


def test_the_never_cancelled_token_does_nothing_and_cannot_be_cancelled_by_mistake():
	NEVER_CANCELLED.raise_if_cancelled()

	assert NEVER_CANCELLED.is_cancelled is False
	assert not hasattr(NEVER_CANCELLED, "cancel")


def test_a_cancelled_study_is_not_a_plain_error_so_it_can_be_told_apart():
	assert not issubclass(StudyCancelled, (ValueError, RuntimeError))
	assert issubclass(StudyCancelled, Exception)
