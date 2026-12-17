"""The request the web page builds must be accepted by the API (read from the same file the page's test checks)."""

import json
from pathlib import Path

from backend.app.services.study_request import StudyRequest

CONTRACT = Path(__file__).parent / "fixtures" / "frontend_request.json"


def test_the_request_the_page_builds_is_a_valid_study_request():
	request = StudyRequest(**json.loads(CONTRACT.read_text()))

	assert request.settings.house_count == len(request.houses) == 4
	assert [layout.kind for layout in request.layouts] == ["star", "drawn"]
	assert request.layouts[1].links == ((0, 1), (1, 3))
	assert request.settings.cohorts[0].share_percent == 100
