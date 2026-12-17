"""Excel reports: start building one for a saved run, then download it when the job is done (F1, D20)."""

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

XLSX_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"  # CONVENTION: the Excel file type


def build_router(runner, report_service):
	# building repeats the study, so it is a background job like any other; downloading only serves the file
	router = APIRouter()

	@router.post("/runs/{run_id}/report", status_code=202)
	def start_report(run_id: str):
		# an unknown run is a 404 before any job is made
		report_service.report_path(run_id)
		job = runner.submit(lambda running_job: report_service.build(run_id, running_job))

		return {"job_id": job.job_id, "status_url": f"/jobs/{job.job_id}"}

	@router.get("/runs/{run_id}/report.xlsx")
	def download_report(run_id: str):
		# the file exists only after a report job has finished
		path = report_service.report_path(run_id)
		if not path.is_file():
			raise HTTPException(
				status_code=404, detail=f"The report for run {run_id} has not been built yet."
			)

		return FileResponse(path, media_type=XLSX_TYPE, filename=f"nomzamo-{run_id}.xlsx")

	return router
