"""The error raised when an uploaded demand file cannot be used, written for the engineer."""

from backend.app import defaults


class DemandFileError(ValueError):
	"""Carries every problem found, so the engineer can fix the file in one go."""

	def __init__(self, problems, max_shown=defaults.MAX_PROBLEMS_SHOWN):
		# the first few are shown in the message; all of them stay available for the screen
		self.problems = list(problems)
		shown = self.problems[:max_shown]
		hidden_count = len(self.problems) - len(shown)
		lines = [f"- {problem}" for problem in shown]
		if hidden_count > 0:
			lines.append(f"- ...and {hidden_count} more.")

		super().__init__("The demand file has problems:\n" + "\n".join(lines))

		return
