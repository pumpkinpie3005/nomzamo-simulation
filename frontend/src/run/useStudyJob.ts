import { useCallback, useEffect, useRef, useState } from "react";
import type { ApiClient } from "../api/ApiClient";

export type RunState =
	| { phase: "idle" }
	| { phase: "running"; message: string }
	| { phase: "done"; runId: string }
	| { phase: "cancelled" }
	| { phase: "failed"; error: string };

type JobClient = Pick<ApiClient, "startStudy" | "getJob" | "cancelJob">;

function sleep(milliseconds: number): Promise<void> {
	return new Promise((resolve) => setTimeout(resolve, milliseconds));
}

function sentenceOf(problem: unknown): string {
	return problem instanceof Error ? problem.message : "Something went wrong.";
}

// Starts a study and asks how its job is going until it is done or has failed. Stops asking when the page goes away.
export function useStudyJob(client: JobClient, pollMilliseconds: number) {
	const [state, setState] = useState<RunState>({ phase: "idle" });
	const alive = useRef(true);
	const jobId = useRef<string | null>(null);
	const stopAsked = useRef(false); // a Stop pressed before the server has given the job an id

	useEffect(() => {
		alive.current = true;
		return () => {
			alive.current = false;
		};
	}, []);

	const start = useCallback(
		async (request: unknown) => {
			jobId.current = null;
			stopAsked.current = false;
			setState({ phase: "running", message: "Sending the study." });
			try {
				const started = await client.startStudy(request);
				jobId.current = started.job_id;
				if (stopAsked.current) {
					await client.cancelJob(started.job_id);
				}
				await follow(started.job_id);
			} catch (problem) {
				if (alive.current) {
					setState({ phase: "failed", error: sentenceOf(problem) });
				}
			}

			async function follow(jobId: string) {
				while (alive.current) {
					const job = await client.getJob(jobId);
					if (job.status === "done") {
						setState({ phase: "done", runId: job.run_id as string });
						return;
					}
					if (job.status === "cancelled") {
						setState({ phase: "cancelled" });
						return;
					}
					if (job.status === "failed") {
						setState({ phase: "failed", error: job.error ?? "The study failed." });
						return;
					}
					setState({ phase: "running", message: job.message });
					await sleep(pollMilliseconds);
				}
			}
		},
		[client, pollMilliseconds],
	);

	// Asks the server to stop the study; the job ends as cancelled at its next safe point, which the polling then shows.
	const stop = useCallback(async () => {
		stopAsked.current = true;
		setState({ phase: "running", message: "Stopping the study." });
		try {
			if (jobId.current !== null) {
				await client.cancelJob(jobId.current);
			}
		} catch (problem) {
			setState({ phase: "failed", error: sentenceOf(problem) });
		}
	}, [client]);

	return { state, start, stop };
}
