"""The saved summary the page reads must keep the shape of the real summary (the page's test reads the same file)."""

import json
from pathlib import Path

from backend.app.engine.pvgis_cache import PvgisCache
from backend.app.services.study_input_factory import StudyInputFactory
from backend.app.services.study_pipeline_factory import StudyPipelineFactory
from backend.tests.service_examples import study_request

FIXTURE = Path(__file__).parent / "fixtures" / "frontend_summary.json"


def shape(value):
	# the kinds of things a summary holds, without the numbers: dictionaries by key, lists by their first item
	if isinstance(value, dict):
		return {key: shape(inner) for key, inner in value.items()}
	if isinstance(value, list):
		return [shape(value[0])] if value else []
	return type(value).__name__


def test_the_real_summary_has_the_shape_of_the_file_the_page_reads(tmp_path):
	request = study_request()
	inputs = StudyInputFactory(PvgisCache(tmp_path / "empty cache")).build(request)
	outcome = StudyPipelineFactory().build(request.costs).run(inputs, request.layouts)
	real = outcome.summary.to_dict()
	saved = json.loads(FIXTURE.read_text())

	assert shape(real["community"]) == shape(saved["community"])
	assert shape(real["cost"]) == shape(saved["cost"])
	assert shape(real["layouts"]) == shape(saved["layouts"])
	assert shape(real["sizing"]) == shape(saved["sizing"])
	assert shape(real["check"]) == shape(saved["check"])
	assert list(real) == list(saved)
	assert isinstance(saved["headline"], str)
	assert isinstance(saved["warnings"], list)


def test_the_shape_helper_tells_types_apart():
	assert shape({"a": [1.5], "b": None, "c": "x", "d": True, "e": []}) == {
		"a": ["float"],
		"b": "NoneType",
		"c": "str",
		"d": "bool",
		"e": [],
	}
