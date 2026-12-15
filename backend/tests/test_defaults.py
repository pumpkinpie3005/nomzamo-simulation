"""Checks that the default parameters follow the project rules."""

import re
from pathlib import Path

from backend.app import defaults

DEFAULTS_FILE = Path(defaults.__file__)
ENGINE_FOLDER = DEFAULTS_FILE.parent / "engine"
WEB_LIBRARIES = ("fastapi", "starlette", "uvicorn", "sqlmodel", "flask")
LABELS = ("PLACEHOLDER", "SOURCE", "CONVENTION")


def constant_lines():
	# every line in defaults.py that defines a constant, e.g. NAME = 1.0
	pattern = re.compile(r"^[A-Z][A-Z0-9_]*\s*=")
	lines = DEFAULTS_FILE.read_text().splitlines()

	return [line for line in lines if pattern.match(line)]


def test_every_default_is_labelled_with_its_status():
	# rule 7: each default says whether it is a placeholder, sourced or a convention
	unlabelled = [line for line in constant_lines() if not any(label in line for label in LABELS)]

	assert unlabelled == []


def test_defaults_file_has_constants():
	# guards against the label test passing because the file is empty
	assert len(constant_lines()) >= 10


def test_efficiencies_are_fractions_between_zero_and_one():
	assert 0 < defaults.BATTERY_CHARGE_EFFICIENCY <= 1
	assert 0 < defaults.BATTERY_DISCHARGE_EFFICIENCY <= 1


def test_battery_charge_limits_are_in_order():
	assert 0 <= defaults.BATTERY_MIN_STATE_OF_CHARGE_FRACTION
	assert (
		defaults.BATTERY_MIN_STATE_OF_CHARGE_FRACTION
		< defaults.BATTERY_MAX_STATE_OF_CHARGE_FRACTION
	)
	assert defaults.BATTERY_MAX_STATE_OF_CHARGE_FRACTION <= 1


def test_time_step_is_one_hour():
	# assumption A1: one step is one hour
	assert defaults.TIME_STEP_HOURS == 1.0


def test_engine_folder_has_no_web_imports():
	# rule 10: the engine must not import web libraries
	offenders = []
	for source_file in ENGINE_FOLDER.rglob("*.py"):
		text = source_file.read_text()
		offenders += [
			str(source_file)
			for name in WEB_LIBRARIES
			if re.search(rf"^\s*(import|from)\s+{name}", text, re.MULTILINE)
		]

	assert offenders == []
