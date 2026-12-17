"""What any run history must be able to do. A different database only has to follow this (G2)."""

from abc import ABC, abstractmethod


class ResultRepository(ABC):
	"""Saves, finds, renames and deletes runs, always inside one project. Runs of other projects are never touched."""

	@abstractmethod
	def save(self, record):
		"""Store a run and return it with its new id and date."""

	@abstractmethod
	def load(self, run_id):
		"""Return the run with this id, or raise RunNotFoundError."""

	@abstractmethod
	def list_runs(self, project):
		"""Return the runs of one project, newest first."""

	@abstractmethod
	def list_projects(self):
		"""Return (project name, number of runs) for every project that has runs, sorted by name."""

	@abstractmethod
	def rename(self, run_id, new_name):
		"""Give a saved run a new name and return it."""

	@abstractmethod
	def delete(self, run_id):
		"""Remove one run, leaving every other run as it was."""
