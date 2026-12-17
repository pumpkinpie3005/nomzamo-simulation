import type { ApiClient } from "../api/ApiClient";
import { JOB_POLL_MILLISECONDS } from "../defaults";
import { useReportJob } from "./useReportJob";

interface Props {
	runId: string;
	client: Pick<ApiClient, "startReport" | "getJob" | "reportUrl">;
}

// Makes the Excel report on request, then offers it as a plain download link.
export function ReportButton({ runId, client }: Props) {
	const { state, make } = useReportJob(client, runId, JOB_POLL_MILLISECONDS);

	return (
		<div>
			<button type="button" disabled={state.phase === "making"} onClick={make}>
				Make the Excel report
			</button>
			{state.phase === "making" ? <p role="status">Writing the report. Large villages take a while.</p> : null}
			{state.phase === "ready" ? (
				<p role="status">
					<a href={client.reportUrl(runId)}>Download the Excel report</a>
				</p>
			) : null}
			{state.phase === "failed" ? <p role="alert">The report could not be made: {state.error}</p> : null}
		</div>
	);
}
