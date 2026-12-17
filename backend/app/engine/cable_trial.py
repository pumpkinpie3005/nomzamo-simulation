"""One cable tried on a whole network: what it costs and whether it passed every check (T25)."""


class CableTrial:
	"""The network laid with one cable, with the feasibility report that came back."""

	def __init__(self, cable_name, capital_cost_rand, report):
		# the report is the checker's own, so every reason for a failure is in the engineer's words
		self._cable_name = cable_name
		self._capital_cost_rand = capital_cost_rand
		self._report = report

		return

	@property
	def cable_name(self):
		# the catalogue name of the cable

		return self._cable_name

	@property
	def capital_cost_rand(self):
		# purchase price of all the cable, spare cables included

		return self._capital_cost_rand

	@property
	def report(self):
		# the feasibility findings for this cable

		return self._report

	def passed(self):
		# true when no limit was broken

		return self._report.is_feasible()

	def reasons(self):
		# why the cable failed, as sentences; empty when it passed

		return self._report.messages()
