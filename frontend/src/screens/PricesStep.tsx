import { NumberField } from "../fields/NumberField";
import { PRICE_FIELDS, valueOf, withValue, type PriceField } from "../draft/priceFields";
import type { StudyDraft } from "../draft/types";

interface StepProps {
	draft: StudyDraft;
	onChange: (draft: StudyDraft) => void;
}

const GROUPS: { id: PriceField["group"]; title: string }[] = [
	{ id: "tariffs", title: "Prices for traded energy" },
	{ id: "costs", title: "Equipment costs" },
	{ id: "target", title: "Service target" },
	{ id: "network", title: "Network" },
]; // CONVENTION: the order the groups are shown in

// Step 4: every price, cost and the service target, each with its unit and a note on where it comes from.
export function PricesStep({ draft, onChange }: StepProps) {
	return (
		<div>
			<p>All money is in rand. Every number here can be changed and is saved with the run.</p>
			{GROUPS.map((group) => (
				<fieldset key={group.id}>
					<legend>{group.title}</legend>
					{PRICE_FIELDS.filter((field) => field.group === group.id).map((field) => (
						<NumberField
							key={field.key}
							label={field.label}
							unit={field.unit}
							note={field.note}
							min={field.min}
							step={field.step}
							value={valueOf(draft, field)}
							onChange={(value) => onChange(withValue(draft, field, value))}
						/>
					))}
				</fieldset>
			))}
			<div className="field">
				<input
					id="no-worse-off"
					type="checkbox"
					checked={draft.noHouseWorseOff}
					onChange={(event) => onChange({ ...draft, noHouseWorseOff: event.target.checked })}
				/>
				<label htmlFor="no-worse-off">No house worse off than standing alone</label>
				<small className="note">When on, a house is flagged if its net bill is above zero and its service did not improve.</small>
			</div>
			<p>Cable sizes and prices come from the built-in cable table and are not edited here yet.</p>
		</div>
	);
}
