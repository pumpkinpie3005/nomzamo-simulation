"""A quick look at a running server: is it up, can the page's address call it, and can it list projects?
Run against a deployed server with: uv run python -m backend.app.api.smoke_check https://api.example https://page.example"""

import sys

import httpx


class SmokeCheck:
	"""Asks a server three plain questions and returns what is wrong, in sentences. An empty list means it is fine."""

	def __init__(self, client, page_origin):
		# the client is given (a real HTTP client, or a test client), so the check works on any server
		self._client = client
		self._page_origin = page_origin

		return

	def problems(self):
		# every check runs, so one report shows everything that is wrong
		return self._health_problems() + self._origin_problems() + self._project_problems()

	def _health_problems(self):
		# the same address the host uses to decide the service is alive
		response = self._client.get("/health")
		if response.status_code != 200:
			return [f"The health check answered {response.status_code}, not 200."]

		return []

	def _origin_problems(self):
		# the browser asks this before the page may call the API
		response = self._client.options(
			"/health",
			headers={"Origin": self._page_origin, "Access-Control-Request-Method": "GET"},
		)
		if response.headers.get("access-control-allow-origin") != self._page_origin:
			return [f"The server does not allow the page at {self._page_origin} to call it."]

		return []

	def _project_problems(self):
		# proves the history file can be read
		response = self._client.get("/projects")
		if response.status_code != 200:
			return [f"The list of projects answered {response.status_code}, not 200."]

		return []


def main(arguments):
	# prints the problems and returns the exit code: 0 when the server is fine
	if len(arguments) != 2:
		print("Usage: python -m backend.app.api.smoke_check API_URL PAGE_URL")

		return 2
	api_url, page_origin = arguments
	with httpx.Client(base_url=api_url.rstrip("/"), timeout=60) as client:
		problems = SmokeCheck(client, page_origin.rstrip("/")).problems()
	for problem in problems:
		print(problem)
	if not problems:
		print("The server is up, allows the page and lists projects.")

	return 1 if problems else 0


if __name__ == "__main__":
	sys.exit(main(sys.argv[1:]))
