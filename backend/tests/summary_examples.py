"""A made-up finished study with round numbers, so every summary value can be checked by hand.

Ten houses, all of cohort a (cohort b rounded to no houses). Standing alone costs R200 a year. The star layout
costs R120 of equipment plus R30 of cable (R150) and the ring cannot be built. Cohort a: 20 W and 40 Wh alone,
15 W and 30 Wh linked. The check: 9 of 10 houses meet the target, cohort a leaves 7% unmet (the target is 5%),
one house is worse off, 3500 Wh unmet against 8000 Wh alone, 2500 Wh sold, 120 Wh lost in cables.
"""

import numpy as np

from backend.app.engine.cable_selection import CableSelection
from backend.app.engine.cable_trial import CableTrial
from backend.app.engine.community_sizing_result import CommunitySizingResult
from backend.app.engine.feasibility_report import FeasibilityReport
from backend.app.engine.harm_report import HarmReport
from backend.app.engine.layout_cost import LayoutCost
from backend.app.engine.layout_ranking import LayoutRanking
from backend.tests.study_examples import inputs

SIZING = CommunitySizingResult(
	(10,),
	(np.array([15.0]), np.array([30.0])),
	[12.0],
	(np.array([20.0]), np.array([40.0])),
	[20.0],
)


def village():
	# cohort b has 5% of ten houses, which rounds to nobody
	study = inputs(day_count=2, shares=(95.0, 5.0), house_count=10)

	return study, study.cohort_profiles()


def ranking():
	passed = CableSelection([CableTrial("10 mm2", 3000.0, FeasibilityReport())])
	failed_report = FeasibilityReport()
	failed_report.add("cable current", "A cable carries too much.")
	failed = CableSelection([CableTrial("2.5 mm2", 100.0, failed_report)])
	star = LayoutCost("star", 120.0, passed, 30.0, SIZING)
	ring = LayoutCost("ring", 90.0, failed, 0.0, SIZING)

	return LayoutRanking(200.0, [ring, star])


class FakeResult:
	"""Just the totals the summary reads from a study result."""

	unmet_watt_hours = np.array([3500.0])
	standalone_unmet_watt_hours = np.array([8000.0])


class FakeCheck:
	"""A check whose answers are fixed, so the summary's arrangement of them can be tested alone."""

	study_result = FakeResult()

	def __init__(self, worse_off=1, meeting=9):
		self._worse_off = worse_off
		self._meeting = meeting

	def houses_meeting_target(self):
		return self._meeting

	def unmet_fraction_by_cohort(self):
		return {"a": 0.07}

	def cohorts_meeting_target(self):
		return {"a": False}

	def harm_report(self):
		return HarmReport(np.arange(10) < self._worse_off, np.zeros(10, dtype=bool))

	def energy_sold_watt_hours(self):
		return 2500.0

	def cable_loss_watt_hours(self):
		return 120.0

	def balance_error_watt_hours(self):
		return 0.0
