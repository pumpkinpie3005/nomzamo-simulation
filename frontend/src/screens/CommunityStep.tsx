import { NumberField } from "../fields/NumberField";
import { TextField } from "../fields/TextField";
import type { StudyDraft } from "../draft/types";

interface StepProps {
	draft: StudyDraft;
	onChange: (draft: StudyDraft) => void;
}

// Step 1: which village, how many households, and which days to simulate.
export function CommunityStep({ draft, onChange }: StepProps) {
	return (
		<div>
			<TextField label="Community name" value={draft.communityName} onChange={(communityName) => onChange({ ...draft, communityName })} />
			<NumberField label="Number of households" value={draft.houseCount} min={1} onChange={(houseCount) => onChange({ ...draft, houseCount })} />
			<TextField label="First day" type="date" value={draft.startDate} onChange={(startDate) => onChange({ ...draft, startDate })} />
			<NumberField label="Days to simulate" value={draft.dayCount} min={1} unit="days" onChange={(dayCount) => onChange({ ...draft, dayCount })} />
			<NumberField label="Random seed" value={draft.seed} onChange={(seed) => onChange({ ...draft, seed })} />
		</div>
	);
}
