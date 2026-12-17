"""Says the API is up and which version of the software is running."""

from fastapi import APIRouter

from backend.app import defaults


def build_router():
	# a router with one route; nothing here needs the database or the runner
	router = APIRouter()

	@router.get("/health")
	def health():
		# the version tells an engineer which code produced a saved run
		return {"status": "ok", "version": defaults.SOFTWARE_VERSION}

	return router
