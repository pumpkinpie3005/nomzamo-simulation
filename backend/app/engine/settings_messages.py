"""Turns technical settings errors into plain English for the settings screen."""

# what each built-in check means, written to follow the setting's name: "<Name> <phrase>."
LIMIT_PHRASES = {
	"greater_than": ("must be above", "gt"),
	"greater_than_equal": ("must be at least", "ge"),
	"less_than": ("must be below", "lt"),
	"less_than_equal": ("must be at most", "le"),
}
ACRONYMS = {"pv": "PV", "tv": "TV"}  # words that stay in capitals in labels
TYPE_PHRASES = {
	"missing": "is required",
	"int_parsing": "must be a whole number",
	"int_from_float": "must be a whole number",
	"float_parsing": "must be a number",
	"bool_parsing": "must be yes or no",
	"date_parsing": "must be a date like 2025-01-31",
	"date_from_datetime_parsing": "must be a date like 2025-01-31",
	"extra_forbidden": "is not a setting this tool knows",
}


def plain_problems(validation_error):
	# one plain sentence per problem, in the order pydantic found them
	problems = _without_length_echoes(validation_error.errors())

	return [_describe(problem) for problem in problems]


def _without_length_echoes(problems):
	# pydantic drops an invalid list entry and then also reports the list as too short;
	# the entry's own error already explains it, so the echo would only confuse
	locations = [problem["loc"] for problem in problems]

	return [
		problem
		for problem in problems
		if not (problem["type"] == "too_short" and _has_deeper_problem(problem["loc"], locations))
	]


def _has_deeper_problem(location, all_locations):
	# true when some other problem sits inside this location, such as ('items', 0, ...) inside ('items',)

	return any(
		other[: len(location)] == location and len(other) > len(location) for other in all_locations
	)


def _describe(problem):
	# our own checks already write full sentences; built-in checks need a name and a phrase
	if problem["type"] == "value_error":
		return str(problem["ctx"]["error"])

	return f"{_label(problem['loc'])} {_phrase(problem)}."


def _label(location):
	# ('items', 0, 'share_percent') becomes "Items, item 1, share percent"
	parts = [f"item {part + 1}" if isinstance(part, int) else _words(part) for part in location]
	label = ", ".join(parts)

	return label[0].upper() + label[1:]


def _words(field_name):
	# share_percent becomes "share percent", and pv stays "PV"

	return " ".join(ACRONYMS.get(word, word) for word in field_name.split("_"))


def _phrase(problem):
	# the end of the sentence, taken from the check that failed
	problem_type = problem["type"]
	context = problem.get("ctx", {})

	if problem_type in LIMIT_PHRASES:
		words, limit_name = LIMIT_PHRASES[problem_type]

		return f"{words} {context[limit_name]:g}"

	if problem_type in ("string_too_short", "too_short"):
		return _too_short_phrase(problem_type, context)

	return TYPE_PHRASES.get(problem_type, problem["msg"].rstrip(".").lower())


def _too_short_phrase(problem_type, context):
	# an empty text and an empty list need different words
	if problem_type == "string_too_short":
		return "cannot be empty"

	return f"needs at least {context['min_length']} entry"
