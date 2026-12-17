"""Remembers the one hour that scored highest while a long run is read a chunk at a time (T27c)."""

import numpy as np


class ExtremeHour:
	"""Offered rows and scores chunk after chunk, it keeps only the best row seen so far."""

	def __init__(self):
		# nothing has been offered yet
		self._best_score = -np.inf
		self._best_row = None

		return

	def offer(self, rows, scores):
		# rows are (hours, houses) and scores are one number per hour; ties keep the earlier hour
		scores = np.asarray(scores, dtype=float)
		best = int(np.argmax(scores))
		if scores[best] > self._best_score:
			self._best_score = float(scores[best])
			self._best_row = np.array(rows[best], dtype=float)

		return

	def row(self):
		# the best row, copied; asking before anything was offered is a mistake
		if self._best_row is None:
			raise ValueError("No hours were offered, so there is no extreme hour.")

		return self._best_row.copy()
