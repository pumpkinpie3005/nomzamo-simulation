"""Start a study and ask how it is going. A study can take minutes, so starting one never waits for it (D19)."""

from fastapi import APIRouter

from backend.app.services.study_request import StudyRequest


def build_router(runner, service):
	# the runner owns the worker thread and the service owns the study; the routes only connect them
	router = APIRouter()

	@router.post("/studies", status_code=202)
	def start_study(request: StudyRequest):
		# the answer is the job id; the page asks for the job until it is done
		job = runner.submit(lambda running_job: service.run(request, running_job))

		return {"job_id": job.job_id, "status_url": f"/jobs/{job.job_id}"}

	@router.get("/jobs/{job_id}")
	def job_status(job_id: str):
		# an unknown id becomes a 404 through the exception handler
		return runner.get(job_id).to_dict()

	@router.post("/jobs/{job_id}/cancel")
	def cancel_job(job_id: str):
		# the study stops at its next safe point, so the answer may still say running; the page keeps asking
		return runner.cancel(job_id).to_dict()

	return router
