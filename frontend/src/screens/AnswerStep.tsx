import type { ApiClient } from "../api/ApiClient";
import { CheckList } from "../answer/CheckList";
import { ChartsBlock } from "../answer/ChartsBlock";
import { HeadlineBlock } from "../answer/HeadlineBlock";
import { HouseFilesButton } from "../answer/HouseFilesButton";
import { LayoutTable } from "../answer/LayoutTable";
import { ReportButton } from "../answer/ReportButton";
import { SizingTable } from "../answer/SizingTable";
import { useSavedRun } from "../answer/useSavedRun";

interface Props {
	runId: string | null;
	client: Pick<ApiClient, "getRun" | "startReport" | "getJob" | "reportUrl" | "startHouseFiles" | "houseFilesUrl">;
}

// Step 6: the answer in plain words, the tables and charts behind it, and the Excel report.
export function AnswerStep({ runId, client }: Props) {
	if (runId === null) {
		return <p>Run a study first.</p>;
	}
	return <SavedAnswer runId={runId} client={client} />;
}

function SavedAnswer({ runId, client }: { runId: string; client: Props["client"] }) {
	const state = useSavedRun(client, runId);

	if (state.phase === "loading") {
		return <p role="status">Loading the saved run.</p>;
	}
	if (state.phase === "failed") {
		return <p role="alert">The saved run could not be shown: {state.error}</p>;
	}
	return (
		<div>
			<HeadlineBlock view={state.view} />
			<h3>Layouts compared</h3>
			<LayoutTable layouts={state.view.layouts} />
			<ChartsBlock view={state.view} />
			<h3>Equipment per kind of house</h3>
			<SizingTable sizing={state.view.sizing} />
			<h3>Hour-by-hour check</h3>
			<CheckList check={state.view.check} />
			<h3>Excel report</h3>
			<p>The report holds the inputs, the summary and the hour-by-hour detail.</p>
			<ReportButton runId={runId} client={client} />
			<h3>Every house</h3>
			<p>One CSV file of hours for every house, in one zip. Larger villages take longer than the Excel report.</p>
			<HouseFilesButton runId={runId} client={client} />
		</div>
	);
}
