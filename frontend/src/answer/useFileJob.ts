import { useCallback, useEffect, useRef, useState } from "react";
import type { ApiClient } from "../api/ApiClient";
import type { JobStarted } from "../api/types";
import { sleep } from "../run/sleep";

export type FileJobState = { phase: "idle" } | { phase: "making" } | { phase: "ready" } | { phase: "failed"; error: string };

type JobClient = Pick<ApiClient, "getJob">;

// Asks the server to start a file job (the Excel report, the zip of every house) and waits until the file is ready.
export function useFileJob(client: JobClient, start: () => Promise<JobStarted>, pollMilliseconds: number) {
	const [state, setState] = useState<FileJobState>({ phase: "idle" });
	const alive = useRef(true);

	useEffect(() => {
		alive.current = true;
		return () => {
			alive.current = false;
		};
	}, []);

	const make = useCallback(async () => {
		setState({ phase: "making" });
		try {
			const started = await start();
			while (alive.current) {
				const job = await client.getJob(started.job_id);
				if (job.status === "done") {
					setState({ phase: "ready" });
					return;
				}
				if (job.status === "failed" || job.status === "cancelled") {
					setState({ phase: "failed", error: job.error ?? "The file was not written." });
					return;
				}
				await sleep(pollMilliseconds);
			}
		} catch (problem) {
			setState({ phase: "failed", error: problem instanceof Error ? problem.message : "Something went wrong." });
		}
	}, [client, start, pollMilliseconds]);

	return { state, make };
}
