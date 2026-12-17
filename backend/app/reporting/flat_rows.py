"""Turns nested settings and results into plain (name, value) rows a person can read in Excel."""


class FlatRows:
	"""Names every value by its path, such as costs.discount_rate or layouts[0].kind."""

	def rows(self, data):
		# a dictionary becomes one row per value, in the order it was given
		found = []
		self._walk("", data, found)

		return found

	def _walk(self, path, value, found):
		# dictionaries and lists are opened up; anything else is a row
		if isinstance(value, dict):
			for key, inner in value.items():
				self._walk(f"{path}.{key}" if path else str(key), inner, found)
		elif isinstance(value, (list, tuple)):
			for position, inner in enumerate(value):
				self._walk(f"{path}[{position}]", inner, found)
		else:
			found.append((path, self._plain(value)))

		return

	@staticmethod
	def _plain(value):
		# Excel cells hold text, numbers and true or false; nothing is left to a hidden conversion
		if value is None:
			return ""
		if isinstance(value, (bool, int, float, str)):
			return value

		return str(value)
