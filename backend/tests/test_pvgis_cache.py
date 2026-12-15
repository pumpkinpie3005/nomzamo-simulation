"""Checks that the PVGIS cache stores one file per location and never leaves half files."""

from backend.app import defaults
from backend.app.engine.pvgis_cache import PvgisCache


def test_a_new_cache_is_empty_and_touches_no_folder(tmp_path):
	cache = PvgisCache(tmp_path / "cache")

	assert not cache.contains(-26.53, 29.98)
	assert not (tmp_path / "cache").exists()


def test_what_is_written_can_be_read_back(tmp_path):
	cache = PvgisCache(tmp_path / "cache")
	cache.write_text(-26.53, 29.98, "hello")

	assert cache.contains(-26.53, 29.98)
	assert cache.read_text(-26.53, 29.98) == "hello"


def test_nearby_points_share_a_file_but_far_points_do_not(tmp_path):
	cache = PvgisCache(tmp_path)
	cache.write_text(-26.531, 29.979, "village")

	assert cache.contains(-26.529, 29.981)
	assert not cache.contains(-26.60, 29.98)


def test_writing_again_replaces_the_old_text_and_leaves_no_temporary_file(tmp_path):
	cache = PvgisCache(tmp_path)
	cache.write_text(1.0, 2.0, "old")
	cache.write_text(1.0, 2.0, "new")

	assert cache.read_text(1.0, 2.0) == "new"
	assert [path.suffix for path in tmp_path.iterdir()] == [".json"]


def test_south_and_west_locations_get_valid_distinct_file_names(tmp_path):
	cache = PvgisCache(tmp_path)

	assert cache.path_for(-26.53, 29.98) != cache.path_for(26.53, 29.98)
	assert cache.path_for(-26.53, -29.98).name == "pvgis_-26.53_-29.98.json"


def test_the_default_folder_comes_from_the_defaults_file():
	assert PvgisCache().path_for(0.0, 0.0).parent.as_posix() == defaults.CACHE_DIRECTORY
