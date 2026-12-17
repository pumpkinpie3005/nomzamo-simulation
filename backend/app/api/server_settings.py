"""Where a running server keeps its files and which web addresses may call it. Read from the environment, so a host can change them without code changes."""

from backend.app import defaults

HISTORY_ENVIRONMENT_VARIABLE = (
	"NOMZAMO_HISTORY_DB"  # CONVENTION: the run history file, e.g. on a persistent disk
)
REPORT_ENVIRONMENT_VARIABLE = (
	"NOMZAMO_REPORT_DIR"  # CONVENTION: the folder that holds Excel reports
)
CACHE_ENVIRONMENT_VARIABLE = (
	"NOMZAMO_CACHE_DIR"  # CONVENTION: the folder that holds downloaded solar data
)
ORIGINS_ENVIRONMENT_VARIABLE = (
	"NOMZAMO_ALLOWED_ORIGINS"  # CONVENTION: comma-separated web addresses allowed to call the API
)


class ServerSettings:
	"""Each answer comes from the environment when it is set and from the defaults when it is not."""

	def __init__(self, environment):
		# the environment is given (os.environ in the server, a plain dictionary in tests)
		self._environment = environment

		return

	def history_path(self):
		# an empty value counts as not set, because hosts often create empty variables
		return self._environment.get(HISTORY_ENVIRONMENT_VARIABLE) or defaults.HISTORY_DATABASE_PATH

	def report_folder(self):
		# Excel reports are written here
		return self._environment.get(REPORT_ENVIRONMENT_VARIABLE) or defaults.REPORT_FOLDER

	def cache_directory(self):
		# downloaded solar data is kept here
		return self._environment.get(CACHE_ENVIRONMENT_VARIABLE) or defaults.CACHE_DIRECTORY

	def allowed_origins(self):
		# a comma-separated list; spaces and empty items are ignored
		text = self._environment.get(ORIGINS_ENVIRONMENT_VARIABLE)
		if not text:
			return defaults.ALLOWED_ORIGINS

		return tuple(origin.strip() for origin in text.split(",") if origin.strip())
