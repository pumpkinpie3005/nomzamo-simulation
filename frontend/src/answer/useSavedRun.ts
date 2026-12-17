import { useEffect, useState } from "react";
import type { ApiClient } from "../api/ApiClient";
import type { AnswerView } from "./answerView";
import { readSummary } from "./readSummary";

export type SavedRunState = { phase: "loading" } | { phase: "ready"; view: AnswerView } | { phase: "failed"; error: string };

type Loaded = { runId: string; outcome: Exclude<SavedRunState, { phase: "loading" }> };

// Loads a saved run once and reads its summary; says in a sentence when it cannot.
export function useSavedRun(client: Pick<ApiClient, "getRun">, runId: string): SavedRunState {
	const [loaded, setLoaded] = useState<Loaded | null>(null);

	useEffect(() => {
		let current = true; // a late answer for an older run id must not be shown
		client
			.getRun(runId)
			.then((record) => current && setLoaded({ runId, outcome: { phase: "ready", view: readSummary(record.summary) } }))
			.catch((problem: unknown) => current && setLoaded({ runId, outcome: { phase: "failed", error: problem instanceof Error ? problem.message : "Something went wrong." } }));
		return () => {
			current = false;
		};
	}, [client, runId]);

	// an answer for another run counts as still loading
	return loaded !== null && loaded.runId === runId ? loaded.outcome : { phase: "loading" };
}
