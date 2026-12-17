import { NumberField } from "../fields/NumberField";
import { SliderField } from "../fields/SliderField";
import { TextField } from "../fields/TextField";
import { SHARE_STEP_PERCENT, TOTAL_SHARE_PERCENT } from "../defaults";
import type { CohortDraft } from "../draft/types";

interface CohortRowProps {
	cohort: CohortDraft;
	houseCount: number;
	canRemove: boolean;
	onShare: (sharePercent: number) => void;
	onChange: (cohort: CohortDraft) => void;
	onRemove: () => void;
}

// One kind of household: its name, its share of the village and its equipment.
export function CohortRow({ cohort, houseCount, canRemove, onShare, onChange, onRemove }: CohortRowProps) {
	const houses = Math.round((cohort.sharePercent / TOTAL_SHARE_PERCENT) * houseCount);

	return (
		<fieldset>
			<legend>{cohort.name || "Unnamed"}</legend>
			<TextField label="Name" value={cohort.name} onChange={(name) => onChange({ ...cohort, name })} />
			<SliderField
				label="Share of the village"
				value={cohort.sharePercent}
				min={0}
				max={TOTAL_SHARE_PERCENT}
				step={SHARE_STEP_PERCENT}
				readout={`${cohort.sharePercent}% (about ${houses} houses)`}
				onChange={onShare}
			/>
			<NumberField label="Solar panel" unit="W" value={cohort.panelWatts} onChange={(panelWatts) => onChange({ ...cohort, panelWatts })} />
			<NumberField label="Battery" unit="Wh" value={cohort.batteryWattHours} onChange={(batteryWattHours) => onChange({ ...cohort, batteryWattHours })} />
			<NumberField label="Houses with a fridge" unit="%" value={cohort.fridgePercent} onChange={(fridgePercent) => onChange({ ...cohort, fridgePercent })} />
			<NumberField label="Houses with a TV" unit="%" value={cohort.tvPercent} onChange={(tvPercent) => onChange({ ...cohort, tvPercent })} />
			{canRemove ? (
				<button type="button" onClick={onRemove}>
					Remove {cohort.name || "this kind"}
				</button>
			) : null}
		</fieldset>
	);
}
