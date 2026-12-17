import { priceProblems } from "./priceFields";
import { totalShare } from "./shares";
import type { StudyDraft } from "./types";

// Plain-sentence problems the page can show before anything is sent; the API checks again.
export function problemsWith(draft: StudyDraft): string[] {
	const problems: string[] = [];
	if (draft.communityName.trim() === "") {
		problems.push("Give the community a name.");
	}
	if (!Number.isInteger(draft.houseCount) || draft.houseCount < 1) {
		problems.push("The village needs at least one household.");
	}
	if (!Number.isInteger(draft.dayCount) || draft.dayCount < 1) {
		problems.push("The run needs at least one day.");
	}
	const names = draft.cohorts.map((cohort) => cohort.name.trim());
	if (names.some((name) => name === "")) {
		problems.push("Every kind of household needs a name.");
	}
	if (new Set(names).size !== names.length) {
		problems.push("Two kinds of household have the same name.");
	}
	if (totalShare(draft.cohorts) !== 100) {
		problems.push(`The shares add up to ${totalShare(draft.cohorts)}%, but they must add up to 100%.`);
	}
	return [...problems, ...priceProblems(draft)];
}
