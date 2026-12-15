"""Standing reminders about rules that a calculation cannot settle. Not legal or electrical advice (D9)."""


class ComplianceReminders:
	"""Kept in one place so the website and the Excel file show the same wording."""

	_REMINDERS = (
		(
			"The voltage, current and converter limits are placeholders. Confirm them against SANS 10142-1 "
			"and the cable maker's data before anything is built."
		),
		(
			"IEC TS 61200-101 covers off-grid DC installations up to 60 V but leaves out installations shared "
			"between several users, which a village network is. A qualified engineer must decide which rules apply."
		),
		(
			"Cable current limits depend on how a cable is laid (buried, in air, in conduit). "
			"Check the installation method."
		),
		(
			"Selling electricity between households may need registration or a licence under South African "
			"electricity law. Get legal advice before real trading starts."
		),
		(
			"Distances come from house positions on a flat map. They ignore roads, boundaries, rivers and servitudes."
		),
	)

	@classmethod
	def all(cls):
		# a fresh list, so a caller cannot change the wording for everyone else

		return list(cls._REMINDERS)
