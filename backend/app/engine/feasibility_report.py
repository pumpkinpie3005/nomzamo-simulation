"""The outcome of a feasibility check: plain-English findings, and reminders about what was not checked."""


class FeasibilityReport:
	"""A network is feasible only when no rule was broken. Reminders never change that."""

	def __init__(self, reminders=()):
		# reminders are standing notes about rules a calculation cannot decide, such as licensing
		self._findings = []
		self._reminders = tuple(reminders)

		return

	def add(self, rule, message):
		# one finding per broken rule, written for an engineer to read
		self._findings.append((rule, message))

		return

	def is_feasible(self):
		# no finding means every checked rule held

		return not self._findings

	def broken_rules(self):
		# the short names of the rules that failed, in the order they were found

		return [rule for rule, _ in self._findings]

	def messages(self):
		# the findings as sentences

		return [message for _, message in self._findings]

	def reminders(self):
		# what this check cannot tell you

		return list(self._reminders)
