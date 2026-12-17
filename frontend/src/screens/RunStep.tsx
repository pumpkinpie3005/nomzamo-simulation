import { useState } from "react";
import { problemsBeforeRun } from "../draft/runCheck";
import { toRequest } from "../draft/toRequest";
import type { StudyDraft } from "../draft/types";
import { TextField } from "../fields/TextField";
import { useStudyJob } from "../run/useStudyJob";
import type { ApiClient } from "../api/ApiClient";
import { JOB_POLL_MILLISECONDS } from "../defaults";

interface StepProps {
	draft: StudyDraft;
	client: Pick<ApiClient, "startStudy" | "getJob" | "cancelJob">;
	onFinished: (runId: string) => void;
}

// Step 5: say what is missing, start the study and show how it is going.
export function RunStep({ draft, client, onFinished }: StepProps) {
	const [runName, setRunName] = useState("First look");
	const { state, start, stop } = useStudyJob(client, JOB_POLL_MILLISECONDS);
	const problems = problemsBeforeRun(draft);
	const busy = state.phase === "running";
	const blank = runName.trim() === "";

	return (
		<div>
			<TextField label="Name of this run" value={runName} onChange={setRunName} />
			{problems.length > 0 ? (
				<ul>
					{problems.map((problem) => (
						<li key={problem}>{problem}</li>
					))}
				</ul>
			) : (
				<p>Everything needed is filled in.</p>
			)}
			<button type="button" disabled={problems.length > 0 || busy || blank} onClick={() => start(toRequest(draft, draft.communityName, runName))}>
				Start the study
			</button>
			{state.phase === "running" ? (
				<p role="status">
					{state.message}{" "}
					<button type="button" onClick={stop}>
						Stop the study
					</button>
				</p>
			) : null}
			{state.phase === "cancelled" ? <p role="status">The study was stopped. Nothing was saved.</p> : null}
			{state.phase === "failed" ? <p role="alert">The study could not run: {state.error}</p> : null}
			{state.phase === "done" ? (
				<p role="status">
					The study is finished and saved.{" "}
					<button type="button" onClick={() => onFinished(state.runId)}>
						See the answer
					</button>
				</p>
			) : null}
			<p>Stopping takes effect at the next safe point, which can be a few seconds away. Large villages over long periods take longer.</p>
		</div>
	);
}
