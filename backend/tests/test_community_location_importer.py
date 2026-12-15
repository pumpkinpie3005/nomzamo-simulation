"""Checks reading a file with one row per house, using made-up positions near Ermelo."""

import pytest

from backend.app.engine.community_location_importer import CommunityLocationImporter
from backend.app.engine.location_file_error import LocationFileError

HEADER = "house_id,latitude,longitude\n"
GOOD = HEADER + "a,-26.530,29.980\nb,-26.531,29.980\nc,-26.530,29.981\n"


def write(tmp_path, text, name="houses.csv"):
	path = tmp_path / name
	path.write_text(text, encoding="utf-8")

	return path


def problems_of(tmp_path, text, **settings):
	with pytest.raises(LocationFileError) as caught:
		CommunityLocationImporter().read(write(tmp_path, text), **settings)

	return " | ".join(caught.value.problems)


def test_a_good_file_gives_labels_and_positions_in_file_order(tmp_path):
	locations = CommunityLocationImporter().read(write(tmp_path, GOOD))

	assert locations.labels == ("a", "b", "c")
	assert locations.latitudes.tolist() == [-26.530, -26.531, -26.530]
	assert locations.cohort_names is None


def test_headers_may_use_other_capitals_or_common_alternative_names(tmp_path):
	text = "Household ID,LAT,Lng\nx,-26.5,29.9\ny,-26.6,29.95\n"

	assert CommunityLocationImporter().read(write(tmp_path, text)).labels == ("x", "y")


def test_without_a_house_id_column_houses_are_numbered_in_row_order(tmp_path):
	locations = CommunityLocationImporter().read(
		write(tmp_path, "lat,lon\n-26.5,29.9\n-26.6,29.95\n")
	)

	assert locations.labels == ("House 1", "House 2")


def test_an_optional_cohort_column_is_kept(tmp_path):
	text = (
		GOOD.replace("longitude", "longitude,cohort")
		.replace("29.980\nb", "29.980,Small\nb")
		.replace("29.980\nc", "29.980,Large\nc")
	)
	text = text.rstrip("\n") + ",Small\n"
	locations = CommunityLocationImporter().read(write(tmp_path, text))

	assert locations.cohort_names == ("Small", "Large", "Small")


def test_an_excel_file_is_read_too(tmp_path):
	import pandas as pd

	path = tmp_path / "houses.xlsx"
	pd.DataFrame(
		{"house_id": ["a", "b"], "latitude": [-26.5, -26.51], "longitude": [29.9, 29.91]}
	).to_excel(path, index=False)

	assert CommunityLocationImporter().read(path).count == 2


def test_missing_latitude_or_longitude_headers_are_named_in_the_message(tmp_path):
	assert "longitude" in problems_of(tmp_path, "house_id,latitude\na,-26.5\n")
	assert "latitude" in problems_of(tmp_path, "house_id,longitude\na,29.9\n")


def test_a_blank_or_text_coordinate_is_reported_with_its_row(tmp_path):
	text = HEADER + "a,-26.5,29.9\nb,,29.9\nc,north,29.9\n"
	message = problems_of(tmp_path, text)

	assert "Row 3" in message and "Row 4" in message


def test_coordinates_off_the_globe_ask_whether_they_are_swapped(tmp_path):
	message = problems_of(tmp_path, HEADER + "a,95.5,29.9\nb,-26.5,181.0\n")

	assert "Row 2" in message and "swapped" in message and "Row 3" in message


def test_two_houses_with_the_same_id_are_reported(tmp_path):
	assert "appears twice" in problems_of(tmp_path, HEADER + "a,-26.5,29.9\na,-26.6,29.95\n")


def test_two_houses_at_exactly_the_same_place_are_reported_by_id(tmp_path):
	message = problems_of(tmp_path, HEADER + "a,-26.5,29.9\nb,-26.5,29.9\n")

	assert "Houses a, b have the same position." in message


def test_a_village_spread_over_too_far_is_reported_as_a_likely_typing_error(tmp_path):
	message = problems_of(tmp_path, HEADER + "a,-26.5,29.9\nb,-26.9,29.9\n")

	assert "typing error" in message and "km" in message


def test_the_expected_house_count_must_match(tmp_path):
	assert "3 houses" in problems_of(tmp_path, GOOD, expected_house_count=400)


def test_unknown_or_blank_cohort_names_are_reported_when_the_known_ones_are_given(tmp_path):
	text = "house_id,latitude,longitude,cohort\na,-26.5,29.9,Small\nb,-26.5001,29.9,Tiny\nc,-26.5002,29.9,\n"
	message = problems_of(tmp_path, text, known_cohort_names=["Small", "Large"])

	assert "Row 3" in message and "Tiny" in message and "Row 4" in message


def test_the_message_never_repeats_the_whole_list_of_coordinates(tmp_path):
	text = HEADER + "".join(f"h{n},-26.5,{30.5 + n}\n" for n in range(50))

	with pytest.raises(LocationFileError) as caught:
		CommunityLocationImporter().read(write(tmp_path, text))

	assert str(caught.value).count("\n") <= 7
