"""Checks the limits object, the report and the standing reminders."""

import pytest

from backend.app import defaults
from backend.app.engine.compliance_reminders import ComplianceReminders
from backend.app.engine.electrical_limits import ElectricalLimits
from backend.app.engine.feasibility_report import FeasibilityReport


def test_the_default_limits_come_from_the_settings():
	limits = ElectricalLimits.from_defaults()

	assert limits.max_deviation_fraction == defaults.MAX_VOLTAGE_DEVIATION_FRACTION
	assert limits.max_extra_low_voltage_volts == defaults.MAX_EXTRA_LOW_VOLTAGE_VOLTS


def test_a_bus_exactly_at_the_extra_low_limit_is_allowed():
	limits = ElectricalLimits(0.05, 50.0)

	assert limits.bus_voltage_is_extra_low(50.0)
	assert not limits.bus_voltage_is_extra_low(50.1)


@pytest.mark.parametrize(
	("deviation", "extra_low"), [(0.0, 50.0), (1.5, 50.0), (0.05, 0.0), (-0.1, 50.0)]
)
def test_nonsense_limits_are_refused(deviation, extra_low):
	with pytest.raises(ValueError, match="must be above"):
		ElectricalLimits(deviation, extra_low)


def test_a_report_is_feasible_until_a_rule_is_broken_and_reminders_do_not_change_that():
	report = FeasibilityReport(["check the standard"])

	assert report.is_feasible()
	assert report.reminders() == ["check the standard"]

	report.add("cable current", "too much current")

	assert not report.is_feasible()
	assert report.broken_rules() == ["cable current"]
	assert report.messages() == ["too much current"]


def test_changing_the_reminders_list_does_not_change_the_wording_for_anyone_else():
	ComplianceReminders.all().clear()

	assert len(ComplianceReminders.all()) >= 4
