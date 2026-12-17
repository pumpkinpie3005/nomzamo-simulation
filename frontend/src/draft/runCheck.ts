import { problemsWith } from "./checkDraft";
import type { StudyDraft } from "./types";

// Everything that must be right before a study can start, as plain sentences. The API checks again.
export function problemsBeforeRun(draft: StudyDraft): string[] {
	return [...problemsWith(draft), ...houseProblems(draft), ...layoutProblems(draft)];
}

function houseProblems(draft: StudyDraft): string[] {
	if (draft.houses.length === 0) {
		return ["Add the places of the houses on the Network step."];
	}
	const problems: string[] = [];
	if (draft.houses.length !== draft.houseCount) {
		problems.push(`The village has ${draft.houseCount} households but ${draft.houses.length} places were given.`);
	}
	const kinds = new Set(draft.cohorts.map((cohort) => cohort.name));
	const stranger = draft.houses.find((house) => house.cohort !== null && !kinds.has(house.cohort));
	if (stranger !== undefined) {
		problems.push(`${stranger.label} belongs to ${stranger.cohort}, which is not one of the kinds of household.`);
	}
	return problems;
}

function layoutProblems(draft: StudyDraft): string[] {
	if (draft.layouts.length === 0) {
		return ["Choose at least one layout to compare."];
	}
	const problems: string[] = [];
	const names = draft.layouts.map((layout) => layout.name.trim());
	if (names.some((name) => name === "") || new Set(names).size !== names.length) {
		problems.push("Every layout needs its own name.");
	}
	const everyHouseHasKind = draft.houses.length > 0 && draft.houses.every((house) => house.cohort !== null);
	if (draft.layouts.some((layout) => layout.kind === "cluster") && !everyHouseHasKind) {
		problems.push("A cluster layout needs a cohort for every house.");
	}
	for (const layout of draft.layouts.filter((candidate) => candidate.kind === "drawn" && candidate.links === null)) {
		problems.push(`The drawn layout ${layout.name} has no cables yet.`);
	}
	return problems;
}
