"""The answer of one study, as plain numbers and sentences that can be shown, saved and compared (T27e, D18)."""


class StudySummary:
	"""Holds sections of plain data, a one-sentence headline and a list of warnings. It never holds numpy values."""

	def __init__(self, sections, headline, warnings):
		# sections is a dictionary of plain dictionaries and lists, so it can be stored as JSON (G3)
		self._sections = dict(sections)
		self._headline = headline
		self._warnings = list(warnings)

		return

	@property
	def headline(self):
		# one sentence an engineer can read without opening anything else

		return self._headline

	@property
	def warnings(self):
		# things to look at before trusting the answer; a copy

		return list(self._warnings)

	def section(self, name):
		# one part of the answer by name, with the real names listed when the name is wrong
		if name not in self._sections:
			raise ValueError(
				f"Unknown summary section {name}. Choose one of: {', '.join(self._sections)}."
			)

		return self._sections[name]

	def to_dict(self):
		# everything in one dictionary of plain data, ready for the run history or the web

		return {"headline": self._headline, "warnings": self.warnings, **self._sections}
