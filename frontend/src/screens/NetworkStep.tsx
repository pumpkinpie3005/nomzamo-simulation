import { addDrawn } from "../draft/layouts";
import type { LayoutDraft, StudyDraft } from "../draft/types";
import { DrawnLayoutCard } from "./DrawnLayoutCard";
import { HousesPanel } from "./HousesPanel";
import { LayoutPicker } from "./LayoutPicker";
import { NetworkMap } from "./NetworkMap";

interface StepProps {
	draft: StudyDraft;
	onChange: (draft: StudyDraft) => void;
}

// Step 3: where the houses are, which layouts to compare, and any layout drawn by hand.
export function NetworkStep({ draft, onChange }: StepProps) {
	const withLayouts = (layouts: LayoutDraft[]) => onChange({ ...draft, layouts });
	const replaceAt = (position: number, changed: LayoutDraft) =>
		withLayouts(draft.layouts.map((layout, index) => (index === position ? changed : layout)));
	const removeAt = (position: number) => withLayouts(draft.layouts.filter((_, index) => index !== position));

	return (
		<div>
			<HousesPanel draft={draft} onChange={onChange} />
			<NetworkMap houses={draft.houses} layouts={draft.layouts} />
			<LayoutPicker layouts={draft.layouts} onChange={withLayouts} />
			{draft.houses.length > 0
				? draft.layouts.map((layout, position) =>
						layout.kind === "drawn" ? (
							<DrawnLayoutCard
								key={position} // the position stays the same while the name is typed, so the card keeps its focus
								layout={layout}
								houses={draft.houses}
								onChange={(changed) => replaceAt(position, changed)}
								onRemove={() => removeAt(position)}
							/>
						) : null,
					)
				: null}
			<button type="button" disabled={draft.houses.length < 2} onClick={() => withLayouts(addDrawn(draft.layouts))}>
				Draw my own layout
			</button>
		</div>
	);
}
