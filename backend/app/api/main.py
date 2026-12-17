"""Builds the web API. It only calls the services; the engine knows nothing of it (rule 10)."""

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from backend.app import defaults
from backend.app.api import (
	health_routes,
	house_csv_routes,
	report_routes,
	run_routes,
	study_routes,
)
from backend.app.db.run_not_found_error import RunNotFoundError
from backend.app.services.job_not_found_error import JobNotFoundError


def _not_found(request: Request, problem):
	# a missing run or job is a 404 with the plain sentence the error already carries
	return JSONResponse(status_code=404, content={"detail": str(problem)})


def _invalid(request: Request, problem):
	# a value the record refuses (such as a blank name) is a 422 with the reasons
	return JSONResponse(
		status_code=422,
		content={"detail": problem.errors(include_url=False, include_context=False)},
	)


def create_app(
	repository,
	runner,
	service,
	allowed_origins=defaults.ALLOWED_ORIGINS,
	report_service=None,
	house_csv_service=None,
):
	# everything the routes need is given here, so tests can use a temporary history and a fake service
	app = FastAPI(title="Nomzamo microgrid simulator", version=defaults.SOFTWARE_VERSION)
	app.add_middleware(
		CORSMiddleware,
		allow_origins=list(allowed_origins),
		allow_methods=["*"],
		allow_headers=["*"],
	)
	app.add_exception_handler(RunNotFoundError, _not_found)
	app.add_exception_handler(JobNotFoundError, _not_found)
	app.add_exception_handler(ValidationError, _invalid)
	app.include_router(health_routes.build_router())
	app.include_router(study_routes.build_router(runner, service))
	app.include_router(run_routes.build_router(repository))
	if report_service is not None:
		app.include_router(report_routes.build_router(runner, report_service))
	if house_csv_service is not None:
		app.include_router(house_csv_routes.build_router(runner, house_csv_service))

	return app
