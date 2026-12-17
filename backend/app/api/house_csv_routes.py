"""The zip of every house's hours: start building it for a saved run, then download it when the job is done (F1)."""

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

ZIP_TYPE = "application/zip"  # CONVENTION: the zip file type


def build_router(runner, csv_service):
	# building repeats the study, so it is a background job like any other; downloading only serves the file
	router = APIRouter()

	@router.post("/runs/{run_id}/houses", status_code=202)
	def start_export(run_id: str):
		# an unknown run is a 404 before any job is made
		csv_service.zip_path(run_id)
		job = runner.submit(lambda running_job: csv_service.build(run_id, running_job))

		return {"job_id": job.job_id, "status_url": f"/jobs/{job.job_id}"}

	@router.get("/runs/{run_id}/houses.zip")
	def download_export(run_id: str):
		# the file exists only after an export job has finished
		path = csv_service.zip_path(run_id)
		if not path.is_file():
			raise HTTPException(
				status_code=404, detail=f"The house files for run {run_id} have not been built yet."
			)

		return FileResponse(path, media_type=ZIP_TYPE, filename=f"nomzamo-{run_id}-houses.zip")

	return router
