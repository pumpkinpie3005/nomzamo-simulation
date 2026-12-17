import { useCallback } from "react";
import type { ApiClient } from "../api/ApiClient";
import { FileJobButton } from "./FileJobButton";

interface Props {
	runId: string;
	client: Pick<ApiClient, "startReport" | "getJob" | "reportUrl">;
}

const WORDS = {
	button: "Make the Excel report",
	working: "Writing the report. Large villages take a while.",
	link: "Download the Excel report",
	failure: "The report could not be made",
};

// The Excel report of a run: inputs, summary and the hours of a sample of houses.
export function ReportButton({ runId, client }: Props) {
	const start = useCallback(() => client.startReport(runId), [client, runId]);

	return <FileJobButton client={client} start={start} downloadUrl={client.reportUrl(runId)} words={WORDS} />;
}
