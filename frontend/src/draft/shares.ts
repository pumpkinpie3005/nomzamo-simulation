import { TOTAL_SHARE_PERCENT } from "../defaults";
import type { CohortDraft } from "./types";

const ROUNDING_PLACES = 100; // CONVENTION: shares are kept to two decimals

function rounded(value: number): number {
	return Math.round(value * ROUNDING_PLACES) / ROUNDING_PLACES;
}

// Moves one cohort to a new share and scales the others so the total stays 100.
export function setShare(cohorts: CohortDraft[], id: number, wanted: number): CohortDraft[] {
	if (cohorts.length === 1) {
		return cohorts.map((cohort) => ({ ...cohort, sharePercent: TOTAL_SHARE_PERCENT }));
	}
	const share = Math.min(Math.max(wanted, 0), TOTAL_SHARE_PERCENT);
	const others = cohorts.filter((cohort) => cohort.id !== id);
	const otherTotal = others.reduce((sum, cohort) => sum + cohort.sharePercent, 0);
	const room = TOTAL_SHARE_PERCENT - share;
	const scaled = cohorts.map((cohort) => {
		if (cohort.id === id) {
			return { ...cohort, sharePercent: rounded(share) };
		}
		const fraction = otherTotal > 0 ? cohort.sharePercent / otherTotal : 1 / others.length;
		return { ...cohort, sharePercent: rounded(room * fraction) };
	});
	return fixRounding(scaled, id);
}

// Rounding can leave 99.99 or 100.01; the last cohort other than the moved one takes the difference.
function fixRounding(cohorts: CohortDraft[], keepId: number): CohortDraft[] {
	const difference = rounded(TOTAL_SHARE_PERCENT - totalShare(cohorts));
	const takerId = cohorts.filter((cohort) => cohort.id !== keepId).slice(-1)[0].id;
	return cohorts.map((cohort) =>
		cohort.id === takerId ? { ...cohort, sharePercent: rounded(cohort.sharePercent + difference) } : cohort,
	);
}

// Splits the whole village equally, used after a cohort is added or removed.
export function evenShares(cohorts: CohortDraft[]): CohortDraft[] {
	const each = rounded(TOTAL_SHARE_PERCENT / cohorts.length);
	const evened = cohorts.map((cohort) => ({ ...cohort, sharePercent: each }));
	const difference = rounded(TOTAL_SHARE_PERCENT - each * cohorts.length);
	return evened.map((cohort, index) =>
		index === evened.length - 1 ? { ...cohort, sharePercent: rounded(cohort.sharePercent + difference) } : cohort,
	);
}

export function totalShare(cohorts: CohortDraft[]): number {
	return rounded(cohorts.reduce((sum, cohort) => sum + cohort.sharePercent, 0));
}
