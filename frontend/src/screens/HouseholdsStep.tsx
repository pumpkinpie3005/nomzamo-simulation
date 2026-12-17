import { newCohort } from "../draft/newDraft";
import { evenShares, setShare, totalShare } from "../draft/shares";
import type { CohortDraft, StudyDraft } from "../draft/types";
import { CohortRow } from "./CohortRow";
import { DiversitySliders } from "./DiversitySliders";

interface StepProps {
	draft: StudyDraft;
	onChange: (draft: StudyDraft) => void;
}

// Step 2: the kinds of household as percentages, and the two diversity sliders.
export function HouseholdsStep({ draft, onChange }: StepProps) {
	const nextId = Math.max(0, ...draft.cohorts.map((cohort) => cohort.id)) + 1;
	const withCohorts = (cohorts: CohortDraft[]) => onChange({ ...draft, cohorts });
	const replace = (changed: CohortDraft) =>
		withCohorts(draft.cohorts.map((cohort) => (cohort.id === changed.id ? changed : cohort)));

	return (
		<div>
			<p>
				Shares add up to {totalShare(draft.cohorts)}%. Moving one slider rescales the others.
			</p>
			{draft.cohorts.map((cohort) => (
				<CohortRow
					key={cohort.id}
					cohort={cohort}
					houseCount={draft.houseCount}
					canRemove={draft.cohorts.length > 1}
					onShare={(share) => withCohorts(setShare(draft.cohorts, cohort.id, share))}
					onChange={replace}
					onRemove={() => withCohorts(evenShares(draft.cohorts.filter((other) => other.id !== cohort.id)))}
				/>
			))}
			<button type="button" onClick={() => withCohorts(evenShares([...draft.cohorts, newCohort(nextId, `Kind ${nextId}`, 0)]))}>
				Add a kind of household
			</button>
			<DiversitySliders draft={draft} onChange={onChange} />
		</div>
	);
}
