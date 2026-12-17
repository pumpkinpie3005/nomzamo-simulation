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
	client: Pick<ApiClient, "startStudy" | "getJob">;
	onFinished: (runId: string) => void;
}

// Step 5: say what is missing, start the study and show how it is going.
export function RunStep({ draft, client, onFinished }: StepProps) {
	const [runName, setRunName] = useState("First look");
	const { state, start } = useStudyJob(client, JOB_POLL_MILLISECONDS);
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
			{state.phase === "running" ? <p role="status">{state.message}</p> : null}
			{state.phase === "failed" ? <p role="alert">The study could not run: {state.error}</p> : null}
			{state.phase === "done" ? (
				<p role="status">
					The study is finished and saved.{" "}
					<button type="button" onClick={() => onFinished(state.runId)}>
						See the answer
					</button>
				</p>
			) : null}
			<p>A study cannot be stopped once it has started. Large villages over long periods take longer.</p>
		</div>
	);
}
