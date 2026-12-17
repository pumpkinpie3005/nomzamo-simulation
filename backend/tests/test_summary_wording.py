"""Checks the headline and warnings, and the summary object that carries them."""

import pytest

from backend.app.engine.cable_segment_set import CableSegmentSet
from backend.app.engine.layout_ranking import LayoutRanking
from backend.app.engine.network_topology import NetworkTopology
from backend.app.engine.study_summary_builder import StudySummaryBuilder
from backend.app.engine.summary_wording import SummaryWording
from backend.tests.flow_examples import network_with_lengths
from backend.tests.network_examples import CATALOGUE
from backend.tests.summary_examples import FakeCheck, ranking, village

WORDING = SummaryWording()


def test_the_headline_says_what_linking_saves():
	assert WORDING.headline(ranking()) == (
		"Linking the houses with the star layout and 10 mm2 cable costs R150 a year against R200 "
		"for upgrading each house on its own: a saving of R50 a year (25%)."
	)


def test_the_headline_says_so_when_linking_does_not_pay():
	dear = LayoutRanking(100.0, ranking().ranked())

	assert WORDING.headline(dear) == (
		"Linking does not pay: the best layout (star, 10 mm2 cable) costs R150 a year "
		"against R100 for upgrading each house on its own."
	)


def test_the_headline_says_so_when_nothing_can_be_built():
	hopeless = LayoutRanking(200.0, ranking().unbuildable())

	assert (
		WORDING.headline(hopeless)
		== "None of the layouts you gave can be built with the cables in the catalogue."
	)


def test_warnings_name_the_layout_the_empty_cohort_the_missed_target_and_the_harm():
	study, _ = village()
	topology = network_with_lengths([-1, 0], [10.0])
	warnings = WORDING.warnings(study, ranking(), topology, FakeCheck())

	assert warnings == [
		"The layout 'ring' cannot be built with any cable in the catalogue.",
		"The cohort 'b' has no houses after rounding, so it was left out.",
		"The cohort 'a' leaves 7.0% of its demand unmet; the allowed share is 5.0%.",
		"1 of 10 houses miss the allowed share of unmet demand.",
		"1 house is worse off than if they stood alone.",
	]


def test_the_harm_warning_uses_the_plural_for_several_houses():
	study, _ = village()
	warnings = WORDING.warnings(study, ranking(), None, FakeCheck(worse_off=3))

	assert "3 houses are worse off than if they stood alone." in warnings


def test_an_approximate_layout_is_flagged():
	study, _ = village()

	segments = CableSegmentSet.uniform(CATALOGUE, [10.0], "c")
	ring = NetworkTopology(
		[-1, 0], 2, segments, approximation_note="a ring was flattened to a tree"
	)
	warnings = WORDING.warnings(study, ranking(), ring, None)

	assert "The best layout is an approximation: a ring was flattened to a tree" in warnings


def test_with_no_check_only_the_layout_and_cohort_warnings_remain():
	study, _ = village()
	warnings = WORDING.warnings(study, ranking(), None, None)

	assert len(warnings) == 2


def test_the_builder_joins_the_sections_the_headline_and_the_warnings():
	study, profiles = village()
	summary = StudySummaryBuilder().build(study, profiles, ranking(), None, FakeCheck())
	data = summary.to_dict()

	assert data["headline"].startswith("Linking the houses with the star layout")
	assert len(data["warnings"]) == 5
	assert data["cost"]["saving_rand_per_year"] == 50.0
	assert summary.section("sizing")[0]["cohort"] == "a"
	with pytest.raises(ValueError, match="Choose one of: community, cost"):
		summary.section("nope")


def test_the_summary_hands_out_copies_of_its_warnings():
	study, profiles = village()
	summary = StudySummaryBuilder().build(study, profiles, ranking(), None, FakeCheck())
	summary.warnings.clear()

	assert len(summary.warnings) == 5


def test_no_missed_target_warning_when_every_house_meets_it():
	study, _ = village()
	warnings = WORDING.warnings(study, ranking(), None, FakeCheck(meeting=10))

	assert not any("miss the allowed share" in warning for warning in warnings)
