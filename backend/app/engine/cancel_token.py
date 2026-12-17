"""A way to ask a running study to stop. It is plain Python, so the engine needs no web code for it."""

import threading


class StudyCancelled(Exception):
	"""Raised inside a study at a safe point after someone asked it to stop. Not an error in the study."""


class CancelToken:
	"""Whoever starts a study keeps the token and calls cancel(); the study checks it at safe points."""

	def __init__(self):
		# an event is safe to set from one thread while another thread reads it
		self._asked = threading.Event()

		return

	def cancel(self):
		# the study stops the next time it checks, not at once

		self._asked.set()

		return

	@property
	def is_cancelled(self):
		# true once cancel() has been called

		return self._asked.is_set()

	def raise_if_cancelled(self):
		# called between stages, layouts and chunks of days, where stopping leaves nothing half-done
		if self._asked.is_set():
			raise StudyCancelled("The study was stopped.")

		return


class NeverCancelled:
	"""The token used when nobody can cancel (a script or a test), so the engine never needs an if-None check."""

	is_cancelled = False

	def raise_if_cancelled(self):
		# nothing to do

		return


NEVER_CANCELLED = NeverCancelled()
