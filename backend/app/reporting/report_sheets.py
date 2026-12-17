"""The rows of the Inputs and Summary sheets (F1). The houses' places are left out on purpose (POPIA)."""

from backend.app.reporting.flat_rows import FlatRows

REPORT_FIELDS = (
	"project",
	"run_name",
	"settings",
	"layouts",
	"costs",
)  # the houses go in as a count only


class ReportSheets:
	"""Builds the rows that say what was asked and what came out. It writes nothing itself."""

	def __init__(self, flat_rows=None):
		# the row maker can be swapped in a test
		self._flat = flat_rows or FlatRows()

		return

	def inputs_rows(self, request, software_version, created_text):
		# everything that decides the answer, so the run can be repeated from this sheet alone
		data = request.model_dump(mode="json", include=set(REPORT_FIELDS))
		header = [
			("software_version", software_version),
			("created", created_text),
			("house_count", len(request.houses)),
		]

		return header + self._flat.rows(data)

	def summary_rows(self, summary):
		# the headline first, then warnings, then every section by path
		rows = [("headline", summary.headline)]
		rows += [("warning", text) for text in summary.warnings]
		sections = summary.to_dict()
		sections.pop("headline")
		sections.pop("warnings")

		return rows + self._flat.rows(sections)
