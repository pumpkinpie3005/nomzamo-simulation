import { useCallback, useEffect, useRef, useState } from "react";
import type { ApiClient } from "../api/ApiClient";
import { sleep } from "../run/sleep";

export type ReportState = { phase: "idle" } | { phase: "making" } | { phase: "ready" } | { phase: "failed"; error: string };

type ReportClient = Pick<ApiClient, "startReport" | "getJob">;

// Asks the server to write the Excel report for a run and waits until the file is ready to download.
export function useReportJob(client: ReportClient, runId: string, pollMilliseconds: number) {
	const [state, setState] = useState<ReportState>({ phase: "idle" });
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
			const started = await client.startReport(runId);
			while (alive.current) {
				const job = await client.getJob(started.job_id);
				if (job.status === "done") {
					setState({ phase: "ready" });
					return;
				}
				if (job.status === "failed" || job.status === "cancelled") {
					setState({ phase: "failed", error: job.error ?? "The report was not written." });
					return;
				}
				await sleep(pollMilliseconds);
			}
		} catch (problem) {
			setState({ phase: "failed", error: problem instanceof Error ? problem.message : "Something went wrong." });
		}
	}, [client, runId, pollMilliseconds]);

	return { state, make };
}
