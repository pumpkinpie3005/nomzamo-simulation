// The shapes the API sends back. They mirror backend/app/api and are plain data.
export type JobStatus = "queued" | "running" | "done" | "failed" | "cancelled";

export interface JobView {
	job_id: string;
	status: JobStatus;
	message: string;
	run_id: string | null;
	error: string | null;
}

export interface JobStarted {
	job_id: string;
	status_url: string;
}

export interface RunListing {
	run_id: string;
	name: string;
	created_at: string;
	software_version: string;
	headline: string | null;
}

export interface ProjectListing {
	project: string;
	run_count: number;
}

export interface RunRecord {
	run_id: string;
	project: string;
	name: string;
	created_at: string;
	software_version: string;
	settings: Record<string, unknown>;
	summary: Record<string, unknown>;
}

export interface Health {
	status: string;
	version: string;
}
