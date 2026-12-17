"""The run history: list a project's runs, open one, rename it, delete it (G1, G3)."""

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict


class RenameRequest(BaseModel):
	"""The only thing that can be changed about a saved run."""

	model_config = ConfigDict(extra="forbid")

	name: str


def _listing(record):
	# what the Past runs page needs to show a row; the full answer is fetched by id
	return {
		"run_id": record.run_id,
		"name": record.name,
		"created_at": record.created_at.isoformat(),
		"software_version": record.software_version,
		"headline": record.summary.get("headline"),
	}


def build_router(repository):
	# every route works inside one project or on one run id; other runs are never touched
	router = APIRouter()

	@router.get("/projects")
	def list_projects():
		# every community that has saved runs, so the page can offer them
		return [{"project": name, "run_count": count} for name, count in repository.list_projects()]

	@router.get("/projects/{project}/runs")
	def list_runs(project: str):
		# newest first
		return [_listing(record) for record in repository.list_runs(project)]

	@router.get("/runs/{run_id}")
	def open_run(run_id: str):
		# the whole record: settings and summary
		return repository.load(run_id).model_dump(mode="json")

	@router.patch("/runs/{run_id}")
	def rename_run(run_id: str, change: RenameRequest):
		# a blank name is refused by the record and reported as a 422
		return repository.rename(run_id, change.name).model_dump(mode="json")

	@router.delete("/runs/{run_id}", status_code=204)
	def delete_run(run_id: str):
		# only this run goes
		repository.delete(run_id)

	return router
