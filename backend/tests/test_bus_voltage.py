"""The bus voltage is a setting of the request, so the page can compare 12, 24 and 48 V (T42)."""

import pytest
from pydantic import ValidationError

from backend.app import defaults
from backend.app.engine.pvgis_cache import PvgisCache
from backend.app.services.study_input_factory import StudyInputFactory
from backend.app.services.study_pipeline_factory import StudyPipelineFactory
from backend.app.services.study_request import StudyRequest
from backend.tests.service_examples import COHORTS, request_data, study_request

SPACING_DEGREES = 0.00027  # about 30 m between houses
VILLAGE_SIZE = 40  # big enough that 12 V cannot carry the current, small enough to be quick


def village_request(volts):
	# forty houses on a grid with one star layout, five days, at the given bus voltage
	houses = [
		{
			"label": f"h{n}",
			"latitude": -26.53 - SPACING_DEGREES * (n // 7),
			"longitude": 29.98 + SPACING_DEGREES * (n % 7),
		}
		for n in range(VILLAGE_SIZE)
	]
	settings = {**request_data()["settings"], "house_count": VILLAGE_SIZE, "day_count": 5}
	settings["cohorts"] = [{**COHORTS[0], "share_percent": 100}]

	return study_request(
		settings=settings,
		houses=houses,
		layouts=[{"name": "star", "kind": "star"}],
		bus_voltage_volts=volts,
	)


def best_layout_is_buildable(volts, folder):
	# runs the whole study and says whether the star could be built
	request = village_request(volts)
	inputs = StudyInputFactory(PvgisCache(folder / "cache")).build(request)
	factory = StudyPipelineFactory()
	outcome = factory.build(request.costs, request.bus_voltage_volts).run(inputs, request.layouts)

	return outcome.summary.section("layouts")[0]["buildable"]


def test_a_request_without_a_voltage_uses_the_default():
	assert study_request().bus_voltage_volts == defaults.BUS_VOLTAGE_VOLTS


def test_a_saved_run_from_before_the_setting_existed_still_loads():
	data = request_data()
	assert "bus_voltage_volts" not in data
	assert StudyRequest(**data).bus_voltage_volts == defaults.BUS_VOLTAGE_VOLTS


@pytest.mark.parametrize("volts", [0, -12])
def test_a_voltage_of_zero_or_less_is_refused(volts):
	with pytest.raises(ValidationError):
		study_request(bus_voltage_volts=volts)


def test_a_higher_voltage_can_make_a_layout_buildable_that_12_volts_cannot(tmp_path):
	assert best_layout_is_buildable(12, tmp_path) is False
	assert best_layout_is_buildable(48, tmp_path) is True
