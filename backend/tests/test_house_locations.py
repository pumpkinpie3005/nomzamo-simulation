"""Checks the positions of the houses and the distances worked out from them."""

import numpy as np
import pytest

from backend.app.engine.house_locations import HouseLocations

# near Ermelo; one degree of latitude is about 111 km, so 0.001 degrees is about 111 m
LATITUDES = [-26.530, -26.531, -26.530]
LONGITUDES = [29.980, 29.980, 29.981]
LABELS = ["a", "b", "c"]


def make(cohorts=None):
	return HouseLocations(LABELS, LATITUDES, LONGITUDES, cohorts)


def test_the_basic_facts_are_kept_in_file_order():
	locations = make()

	assert locations.count == 3
	assert locations.labels == ("a", "b", "c")
	assert locations.cohort_names is None


def test_cohort_names_are_kept_when_given():
	assert make(["Small", "Large", "Small"]).cohort_names == ("Small", "Large", "Small")


def test_the_centre_is_the_average_position():
	locations = make()

	assert locations.centre_latitude == pytest.approx(np.mean(LATITUDES))
	assert locations.centre_longitude == pytest.approx(np.mean(LONGITUDES))


def test_a_thousandth_of_a_degree_of_latitude_is_about_111_metres():
	assert make().distance_metres([0], [1])[0] == pytest.approx(111.2, rel=0.01)


def test_a_thousandth_of_a_degree_of_longitude_is_shorter_by_the_cosine_of_the_latitude():
	expected = 111.2 * np.cos(np.radians(26.53))

	assert make().distance_metres([0], [2])[0] == pytest.approx(expected, rel=0.01)


def test_distances_for_many_pairs_come_back_together_and_are_symmetric():
	locations = make()
	forward = locations.distance_metres([0, 0, 1], [1, 2, 2])
	backward = locations.distance_metres([1, 2, 2], [0, 0, 1])

	assert forward.shape == (3,)
	assert np.allclose(forward, backward)
	assert locations.distance_metres([1], [1])[0] == 0.0


def test_positions_are_metres_east_and_north_of_the_centre_and_add_to_zero():
	positions = make().positions_metres()

	assert positions.shape == (3, 2)
	assert np.allclose(positions.mean(axis=0), 0.0, atol=1e-6)
	assert positions[1, 1] < positions[0, 1]  # b is south of a, so lower north value
	assert positions[2, 0] > positions[0, 0]  # c is east of a


def test_the_span_is_the_longest_stretch_across_the_village():
	assert make().span_metres() == pytest.approx(make().distance_metres([1], [2])[0], rel=0.01)


def test_the_outputs_are_copies_so_callers_cannot_move_a_house():
	locations = make()
	locations.latitudes[:] = 0.0
	locations.positions_metres()[:] = 0.0

	assert locations.latitudes[0] == pytest.approx(-26.530)
	assert locations.positions_metres().std() > 0


@pytest.mark.parametrize(
	"labels, latitudes, longitudes, cohorts",
	[
		(["a"], [1.0, 2.0], [1.0], None),
		(["a", "b"], [1.0, 2.0], [1.0, 2.0], ["x"]),
		([], [], [], None),
	],
)
def test_inconsistent_sizes_or_no_houses_are_refused(labels, latitudes, longitudes, cohorts):
	with pytest.raises(ValueError):
		HouseLocations(labels, latitudes, longitudes, cohorts)


def test_a_hundred_thousand_houses_still_give_positions_quickly():
	generator = np.random.default_rng(1)
	locations = HouseLocations(
		[str(n) for n in range(100_000)],
		-26.5 + generator.random(100_000) * 0.05,
		29.9 + generator.random(100_000) * 0.05,
	)

	assert locations.positions_metres().shape == (100_000, 2)
