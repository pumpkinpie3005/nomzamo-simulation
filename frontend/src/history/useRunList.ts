import { useCallback, useEffect, useState } from "react";
import type { ApiClient } from "../api/ApiClient";
import type { RunListing } from "../api/types";

export type RunListState = { phase: "loading" } | { phase: "ready"; runs: RunListing[] } | { phase: "failed"; error: string };

type Loaded = { key: string; outcome: Exclude<RunListState, { phase: "loading" }> };

// Loads the runs of one project, newest first, and can load them again after a rename or delete.
export function useRunList(client: Pick<ApiClient, "listRuns">, project: string) {
	const [loaded, setLoaded] = useState<Loaded | null>(null);
	const [round, setRound] = useState(0); // goes up by one to ask again
	const key = `${project}#${round}`;

	useEffect(() => {
		let current = true; // a late answer for an older project or round must not be shown
		client
			.listRuns(project)
			.then((runs) => current && setLoaded({ key, outcome: { phase: "ready", runs } }))
			.catch((problem: unknown) => current && setLoaded({ key, outcome: { phase: "failed", error: problem instanceof Error ? problem.message : "Something went wrong." } }));
		return () => {
			current = false;
		};
	}, [client, project, key]);

	const reload = useCallback(() => setRound((value) => value + 1), []);
	const state: RunListState = loaded !== null && loaded.key === key ? loaded.outcome : { phase: "loading" };

	return { state, reload };
}
