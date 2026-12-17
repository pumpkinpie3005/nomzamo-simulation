"""The request the web page builds must be accepted by the API (read from the same file the page's test checks)."""

import json
from pathlib import Path

from backend.app import defaults
from backend.app.engine.cost_assumptions import CostAssumptions
from backend.app.engine.tariff_settings import TariffSettings
from backend.app.services.study_request import StudyRequest

CONTRACT = Path(__file__).parent / "fixtures" / "frontend_request.json"


def test_the_request_the_page_builds_is_a_valid_study_request():
	request = StudyRequest(**json.loads(CONTRACT.read_text()))

	assert request.settings.house_count == len(request.houses) == 4
	assert [layout.kind for layout in request.layouts] == ["star", "drawn"]
	assert request.layouts[1].links == ((0, 1), (1, 3))
	assert request.settings.cohorts[0].share_percent == 100


def test_the_starting_prices_and_costs_on_the_page_are_the_backend_defaults():
	data = json.loads(CONTRACT.read_text())

	assert CostAssumptions(**data["costs"]) == CostAssumptions()
	assert TariffSettings(**data["settings"]["tariffs"]) == TariffSettings()
	assert (
		data["settings"]["allowed_unmet_demand_fraction"] == defaults.ALLOWED_UNMET_DEMAND_FRACTION
	)
	assert data["settings"]["no_house_worse_off"] is True
