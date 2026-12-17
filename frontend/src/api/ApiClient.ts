import { ApiError } from "./ApiError";
import type { Health, JobStarted, JobView, ProjectListing, RunListing, RunRecord } from "./types";

// The only place the page talks to the backend. Components never call fetch themselves.
export class ApiClient {
	private readonly baseUrl: string;
	private readonly fetcher: typeof fetch;

	constructor(baseUrl: string, fetcher: typeof fetch = fetch.bind(globalThis)) {
		this.baseUrl = baseUrl.replace(/\/+$/, ""); // so a trailing slash never makes a double slash
		this.fetcher = fetcher; // given, so a test can pass a fake
	}

	health(): Promise<Health> {
		return this.send<Health>("GET", "/health");
	}

	startStudy(request: unknown): Promise<JobStarted> {
		return this.send<JobStarted>("POST", "/studies", request);
	}

	getJob(jobId: string): Promise<JobView> {
		return this.send<JobView>("GET", `/jobs/${encodeURIComponent(jobId)}`);
	}

	cancelJob(jobId: string): Promise<JobView> {
		return this.send<JobView>("POST", `/jobs/${encodeURIComponent(jobId)}/cancel`);
	}

	listProjects(): Promise<ProjectListing[]> {
		return this.send<ProjectListing[]>("GET", "/projects");
	}

	listRuns(project: string): Promise<RunListing[]> {
		return this.send<RunListing[]>("GET", `/projects/${encodeURIComponent(project)}/runs`);
	}

	getRun(runId: string): Promise<RunRecord> {
		return this.send<RunRecord>("GET", `/runs/${encodeURIComponent(runId)}`);
	}

	renameRun(runId: string, name: string): Promise<RunRecord> {
		return this.send<RunRecord>("PATCH", `/runs/${encodeURIComponent(runId)}`, { name });
	}

	deleteRun(runId: string): Promise<void> {
		return this.send<void>("DELETE", `/runs/${encodeURIComponent(runId)}`);
	}

	startReport(runId: string): Promise<JobStarted> {
		return this.send<JobStarted>("POST", `/runs/${encodeURIComponent(runId)}/report`);
	}

	startHouseFiles(runId: string): Promise<JobStarted> {
		return this.send<JobStarted>("POST", `/runs/${encodeURIComponent(runId)}/houses`);
	}

	houseFilesUrl(runId: string): string {
		// a plain link, because the browser downloads the zip itself
		return `${this.baseUrl}/runs/${encodeURIComponent(runId)}/houses.zip`;
	}

	reportUrl(runId: string): string {
		// a plain link, because the browser downloads the file itself
		return `${this.baseUrl}/runs/${encodeURIComponent(runId)}/report.xlsx`;
	}

	private async send<T>(method: string, path: string, body?: unknown): Promise<T> {
		const response = await this.fetcher(`${this.baseUrl}${path}`, {
			method,
			headers: body === undefined ? undefined : { "Content-Type": "application/json" },
			body: body === undefined ? undefined : JSON.stringify(body),
		});
		if (!response.ok) {
			throw new ApiError(response.status, await this.problemText(response));
		}
		if (response.status === 204) {
			return undefined as T;
		}
		return (await response.json()) as T;
	}

	private async problemText(response: Response): Promise<string> {
		// the API sends {"detail": sentence} or {"detail": [reasons]}; anything else falls back to the status
		try {
			const detail = (await response.json()).detail;
			return typeof detail === "string" ? detail : JSON.stringify(detail);
		} catch {
			return `The server answered ${response.status}.`;
		}
	}
}
