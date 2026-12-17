import type { CheckView } from "./answerView";
import { kwh, percent } from "./formatNumbers";

interface Props {
	check: CheckView | null;
}

// The hour-by-hour check of the best layout, in short sentences.
export function CheckList({ check }: Props) {
	if (check === null) {
		return <p>No layout could be built, so there was no hour-by-hour check.</p>;
	}

	return (
		<ul aria-label="Hour-by-hour check">
			<li>
				{check.housesMeetingTarget} of {check.houseCount} houses meet the allowed share of unmet demand.
			</li>
			<li>{check.housesWorseOff} houses are worse off than on their own.</li>
			<li>
				Unmet demand is {kwh(check.unmetKwh)} when linked and {kwh(check.standaloneUnmetKwh)} on their own.
			</li>
			<li>
				{kwh(check.energySoldKwh)} was sold between houses and {kwh(check.cableLossKwh)} was lost in the cables.
			</li>
			{Object.entries(check.unmetFractionByCohort).map(([cohort, fraction]) => (
				<li key={cohort}>
					{cohort}: {percent(fraction)} unmet, {check.cohortsMeetingTarget[cohort] ? "meets" : "misses"} the target.
				</li>
			))}
		</ul>
	);
}
