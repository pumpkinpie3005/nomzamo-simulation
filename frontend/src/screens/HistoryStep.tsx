import { useState } from "react";
import type { ApiClient } from "../api/ApiClient";
import { PastRunRow } from "../history/PastRunRow";
import { useRunList } from "../history/useRunList";
import { TextField } from "../fields/TextField";

interface Props {
	defaultProject: string;
	client: Pick<ApiClient, "listRuns" | "renameRun" | "deleteRun">;
	onOpen: (runId: string) => void;
}

// Step 7: the saved runs of one project, with open, rename and delete.
export function HistoryStep({ defaultProject, client, onOpen }: Props) {
	const [chosen, setChosen] = useState<string | null>(null); // null until the person changes it
	const project = chosen ?? defaultProject;
	const { state, reload } = useRunList(client, project);
	const [problem, setProblem] = useState<string | null>(null);

	async function change(action: () => Promise<unknown>) {
		// run a rename or delete, show the server's sentence if it refuses, and load the list again
		setProblem(null);
		try {
			await action();
		} catch (error) {
			setProblem(error instanceof Error ? error.message : "Something went wrong.");
		}
		reload();
	}

	return (
		<div>
			<TextField label="Project" value={project} onChange={setChosen} />
			{problem !== null ? <p role="alert">{problem}</p> : null}
			{state.phase === "loading" ? <p role="status">Loading the saved runs.</p> : null}
			{state.phase === "failed" ? <p role="alert">The saved runs could not be listed: {state.error}</p> : null}
			{state.phase === "ready" && state.runs.length === 0 ? <p>This project has no saved runs yet.</p> : null}
			{state.phase === "ready" && state.runs.length > 0 ? (
				<ul aria-label="Saved runs">
					{state.runs.map((run) => (
						<PastRunRow
							key={run.run_id}
							run={run}
							onOpen={onOpen}
							onRename={(runId, name) => change(() => client.renameRun(runId, name))}
							onDelete={(runId) => change(() => client.deleteRun(runId))}
						/>
					))}
				</ul>
			) : null}
		</div>
	);
}
