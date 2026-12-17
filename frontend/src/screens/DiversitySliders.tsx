import { SliderField } from "../fields/SliderField";
import type { StudyDraft } from "../draft/types";

interface DiversityProps {
	draft: StudyDraft;
	onChange: (draft: StudyDraft) => void;
}

const SLIDER_STEP = 0.05; // CONVENTION: the two diversity sliders move in twentieths
const WORDS = ["Identical", "Very alike", "Alike", "Some variety", "Mixed", "Quite different", "Very different"]; // CONVENTION: readout words from low to high

function wordsFor(value: number): string {
	return WORDS[Math.min(WORDS.length - 1, Math.floor(value * WORDS.length))];
}

// The two sliders that make households differ in when they use power and how much they use.
export function DiversitySliders({ draft, onChange }: DiversityProps) {
	return (
		<fieldset>
			<legend>How different are the households?</legend>
			<SliderField
				label="Daily routine diversity"
				value={draft.routineDiversity}
				min={0}
				max={1}
				step={SLIDER_STEP}
				readout={wordsFor(draft.routineDiversity)}
				lowEnd="Everyone follows the same day"
				highEnd="Every house has its own days"
				onChange={(routineDiversity) => onChange({ ...draft, routineDiversity })}
			/>
			<SliderField
				label="Load size diversity"
				value={draft.loadSizeDiversity}
				min={0}
				max={1}
				step={SLIDER_STEP}
				readout={wordsFor(draft.loadSizeDiversity)}
				lowEnd="Every house uses the same energy"
				highEnd="Some use far more than others"
				onChange={(loadSizeDiversity) => onChange({ ...draft, loadSizeDiversity })}
			/>
		</fieldset>
	);
}
