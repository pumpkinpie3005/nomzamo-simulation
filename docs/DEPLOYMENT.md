# Putting the simulator on Render

The repository holds a Render blueprint, `render.yaml`. It describes two things: the API (a web service) and the page (a static site). The steps below are the ones only you can do, because they need your Render account.

## Steps
1. On Render, choose **New, Blueprint** and connect the repository `pumpkinpie3005/nomzamo-simulation`. Render reads `render.yaml` and proposes `nomzamo-api` and `nomzamo-web`.
2. When asked for the two values left blank on purpose, give them after both services exist:
   - On `nomzamo-api`: `NOMZAMO_ALLOWED_ORIGINS` = the web address of `nomzamo-web` (for example `https://nomzamo-web.onrender.com`). Several addresses can be given, separated by commas.
   - On `nomzamo-web`: `VITE_API_URL` = the web address of `nomzamo-api`. The page is rebuilt after you save it, because the address is fixed when the page is built.
3. Check it works: `uv run python -m backend.app.api.smoke_check https://nomzamo-api.onrender.com https://nomzamo-web.onrender.com`. It prints what is wrong in sentences, or says the server is fine.

## What to know about the free plan
- The API goes to sleep when nobody uses it and takes about a minute to wake. The first request after a pause is slow.
- Files are lost on every deploy and restart: the run history, the Excel reports and the cached solar data. Jobs that are running are also lost (D19). For real use, take a paid plan with a persistent disk: uncomment the disk block in `render.yaml` and set `NOMZAMO_HISTORY_DB`, `NOMZAMO_REPORT_DIR` and `NOMZAMO_CACHE_DIR` to folders on it.
- The service must stay at one instance, because jobs and the history are kept by one process.
- There is no sign-in yet. Anyone with the address of the page can see every project. Do not put real household data on a public address until sign-in exists, and never commit house locations (POPIA).

## Settings the server reads
| Variable | Meaning | If not set |
|---|---|---|
| `NOMZAMO_ALLOWED_ORIGINS` | web addresses allowed to call the API | `http://localhost:5173` |
| `NOMZAMO_HISTORY_DB` | the run history file | `data/history.db` |
| `NOMZAMO_REPORT_DIR` | where Excel reports are kept | `data/reports` |
| `NOMZAMO_CACHE_DIR` | where downloaded solar data is kept | `data/cache` |
