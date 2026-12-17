"""Checks the run history over HTTP: list, open, rename and delete, always inside one project."""

from backend.tests.api_examples import make_client, save_run


def test_runs_are_listed_per_project_newest_first_with_their_headline(tmp_path):
	client, repository, _ = make_client(tmp_path)
	older = save_run(repository, "older")
	save_run(repository, "elsewhere", project="Other")
	newer = save_run(repository, "newer")
	rows = client.get("/projects/Nomzamo/runs").json()

	assert [row["run_id"] for row in rows] == [newer.run_id, older.run_id]
	assert rows[0]["headline"] == "newer headline"
	assert set(rows[0]) == {"run_id", "name", "created_at", "software_version", "headline"}
	assert client.get("/projects/Nobody/runs").json() == []


def test_opening_a_run_gives_the_whole_record(tmp_path):
	client, repository, _ = make_client(tmp_path)
	saved = save_run(repository, "full")
	opened = client.get(f"/runs/{saved.run_id}").json()

	assert opened["name"] == "full"
	assert opened["summary"] == {"headline": "full headline"}
	assert opened["run_id"] == saved.run_id


def test_renaming_changes_the_name_and_a_blank_name_is_a_422(tmp_path):
	client, repository, _ = make_client(tmp_path)
	saved = save_run(repository, "old name")
	renamed = client.patch(f"/runs/{saved.run_id}", json={"name": "new name"})
	blank = client.patch(f"/runs/{saved.run_id}", json={"name": "  "})

	assert renamed.json()["name"] == "new name"
	assert blank.status_code == 422
	assert repository.load(saved.run_id).name == "new name"


def test_deleting_one_run_returns_204_and_leaves_the_others(tmp_path):
	client, repository, _ = make_client(tmp_path)
	keep = save_run(repository, "keep")
	drop = save_run(repository, "drop")
	deleted = client.delete(f"/runs/{drop.run_id}")

	assert deleted.status_code == 204
	assert [row["run_id"] for row in client.get("/projects/Nomzamo/runs").json()] == [keep.run_id]
	assert client.get(f"/runs/{drop.run_id}").status_code == 404


def test_an_unknown_run_is_404_for_open_rename_and_delete(tmp_path):
	client, _, _ = make_client(tmp_path)

	assert client.get("/runs/nope").json() == {"detail": "There is no saved run with the id nope."}
	assert client.patch("/runs/nope", json={"name": "x"}).status_code == 404
	assert client.delete("/runs/nope").status_code == 404


def test_rename_refuses_extra_fields(tmp_path):
	client, repository, _ = make_client(tmp_path)
	saved = save_run(repository)

	assert (
		client.patch(f"/runs/{saved.run_id}", json={"name": "x", "project": "y"}).status_code == 422
	)


def test_projects_are_listed_with_their_run_counts(tmp_path):
	client, repository, _ = make_client(tmp_path)

	assert client.get("/projects").json() == []

	save_run(repository, "one")
	save_run(repository, "two")
	save_run(repository, "elsewhere", project="Other")

	assert client.get("/projects").json() == [
		{"project": "Nomzamo", "run_count": 2},
		{"project": "Other", "run_count": 1},
	]
