"""Checks that a study starts at the first sunny hour of day one unless that is switched off (assumption C2)."""

from backend.app.engine.pvgis_cache import PvgisCache
from backend.app.services.study_input_factory import StudyInputFactory
from backend.tests.service_examples import request_data
from backend.tests.service_examples import study_request as make_request

FIRST_SUNNY_HOUR = 5  # the clear-sky sun at Ermelo on 1 January rises in the fifth hour


def inputs_for(tmp_path, **settings):
	data = request_data()
	data["settings"] = {**data["settings"], **settings}
	request = make_request(**data)

	return StudyInputFactory(PvgisCache(tmp_path / "cache")).build(request)


def test_the_run_starts_at_the_first_sunny_hour_by_default(tmp_path):
	axis = inputs_for(tmp_path).time_axis

	assert axis.hour_of_day[0] == FIRST_SUNNY_HOUR
	assert axis.hour_count == 48 - FIRST_SUNNY_HOUR


def test_the_run_starts_at_midnight_when_the_option_is_off(tmp_path):
	axis = inputs_for(tmp_path, start_at_first_solar_hour=False).time_axis

	assert axis.hour_of_day[0] == 0
	assert axis.hour_count == 48


def test_the_chunks_cover_exactly_the_hours_of_the_cut_axis(tmp_path):
	inputs = inputs_for(tmp_path)
	demand_hours = sum(demand.shape[0] for demand, _ in inputs.chunks())
	solar_hours = sum(solar.shape[0] for _, solar in inputs.chunks())

	assert demand_hours == solar_hours == inputs.time_axis.hour_count
