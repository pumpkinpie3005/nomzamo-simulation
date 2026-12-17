"""Checks that layout requests become the right networks, and that bad requests are refused in plain words."""

import pytest
from pydantic import ValidationError

from backend.app import defaults
from backend.app.engine.house_locations import HouseLocations
from backend.app.engine.layout_factory import LayoutFactory
from backend.app.engine.layout_request import LayoutRequest
from backend.tests.layout_examples import assembler, assert_valid_network, locations_from_metres

CORNERS = [[-100.0, -100.0], [100.0, -100.0], [100.0, 100.0], [-100.0, 100.0]]


def factory():
	return LayoutFactory(assembler())


def request(kind, name=None, **extra):
	return LayoutRequest(name=name or kind, kind=kind, cable_name="c", **extra)


def test_every_plain_kind_builds_a_valid_network_for_the_four_houses():
	locations = locations_from_metres(CORNERS)
	built = factory().build_all(
		[request(kind) for kind in ("star", "chain", "ring", "tree")], locations
	)

	assert list(built) == ["star", "chain", "ring", "tree"]
	for network in built.values():
		assert_valid_network(network, 4)


def test_the_star_lays_four_cables_from_each_corner_to_the_centre():
	# 4 x 141.42 m at 18 R per metre
	network = factory().build_all([request("star")], locations_from_metres(CORNERS))["star"]

	assert network.node_count == 5
	assert network.capital_cost_rand() == pytest.approx(4 * 141.42 * 18.0, rel=0.005)


def test_a_drawn_layout_uses_the_cables_the_engineer_drew():
	# houses 0-1, 1-2 and 2-3 along the edges of the square: three 200 m cables
	drawn = request("drawn", links=((0, 1), (1, 2), (2, 3)))
	network = factory().build_all([drawn], locations_from_metres(CORNERS))["drawn"]

	assert network.capital_cost_rand() == pytest.approx(3 * 200.0 * 18.0, rel=0.005)


def test_a_cluster_layout_uses_cohort_names_when_no_labels_are_given():
	base = locations_from_metres(CORNERS)
	grouped = HouseLocations(base.labels, base.latitudes, base.longitudes, ["a", "a", "b", "b"])
	network = factory().build_all([request("cluster")], grouped)["cluster"]

	assert_valid_network(network, 4)


def test_a_cluster_layout_with_its_own_labels_builds_too():
	network = factory().build_all(
		[request("cluster", cluster_labels=("x", "x", "y", "y"))], locations_from_metres(CORNERS)
	)["cluster"]

	assert_valid_network(network, 4)


def test_a_cluster_layout_with_no_groups_anywhere_is_refused_with_advice():
	with pytest.raises(ValueError, match="needs a group for every house"):
		factory().build_all([request("cluster")], locations_from_metres(CORNERS))


def test_two_layouts_with_the_same_name_are_refused():
	with pytest.raises(ValueError, match="Two layouts are both called 'a'"):
		factory().build_all(
			[request("star", "a"), request("tree", "a")], locations_from_metres(CORNERS)
		)


def test_bad_requests_are_refused_when_they_are_made():
	with pytest.raises(ValidationError, match="at least one cable"):
		LayoutRequest(name="d", kind="drawn")
	with pytest.raises(ValidationError):
		LayoutRequest(name="x", kind="donut")
	with pytest.raises(ValidationError):
		LayoutRequest(name="", kind="star")
	with pytest.raises(ValidationError):
		LayoutRequest(name="x", kind="star", colour="red")


def test_the_default_cable_comes_from_the_defaults():
	assert LayoutRequest(name="x", kind="star").cable_name == defaults.DEFAULT_LAYOUT_CABLE_NAME


def test_the_engineers_own_cluster_labels_win_over_the_cohort_names():
	# opposite corners grouped together costs more cable than neighbouring corners, so the two groupings differ
	base = locations_from_metres(CORNERS)
	grouped = HouseLocations(base.labels, base.latitudes, base.longitudes, ["a", "a", "b", "b"])
	own = request("cluster", cluster_labels=("x", "y", "x", "y"))
	plain = factory().build_all([own], base)["cluster"]
	with_cohorts = factory().build_all([own], grouped)["cluster"]
	by_cohort = factory().build_all([request("cluster")], grouped)["cluster"]

	assert with_cohorts.capital_cost_rand() == pytest.approx(plain.capital_cost_rand())
	assert by_cohort.capital_cost_rand() != pytest.approx(plain.capital_cost_rand())


def test_the_kinds_give_different_networks():
	# a star of 4 corners costs 4 x 141 m; a chain 3 x 200 m: different cable totals show the right builder ran
	built = factory().build_all([request("star"), request("chain")], locations_from_metres(CORNERS))

	assert built["star"].capital_cost_rand() != pytest.approx(
		built["chain"].capital_cost_rand(), rel=0.01
	)
