import { LAYOUT_KINDS_TO_COMPARE } from "../defaults";
import { toggleKind } from "../draft/layouts";
import type { LayoutDraft, LayoutKind } from "../draft/types";

interface PickerProps {
	layouts: LayoutDraft[];
	onChange: (layouts: LayoutDraft[]) => void;
}

const PICTURES: Record<string, string> = {
	star: "Every house is joined to one centre.",
	chain: "Houses are joined one after another in a line.",
	ring: "Like a chain, with the last house joined back to the first.",
	tree: "Branches grow out from one centre along the shortest cables.",
	cluster: "Houses of the same kind are joined together, then the groups are joined.",
}; // CONVENTION: one sentence per layout kind, shown beside its tick box

// Tick the layouts to compare; each one is built from the house places.
export function LayoutPicker({ layouts, onChange }: PickerProps) {
	return (
		<fieldset>
			<legend>Layouts to compare</legend>
			{LAYOUT_KINDS_TO_COMPARE.map((kind: LayoutKind) => (
				<div key={kind} className="field">
					<input
						id={`layout-${kind}`}
						type="checkbox"
						checked={layouts.some((layout) => layout.kind === kind)}
						onChange={() => onChange(toggleKind(layouts, kind))}
					/>
					<label htmlFor={`layout-${kind}`}>
						<strong>{kind}</strong>: {PICTURES[kind]}
					</label>
				</div>
			))}
		</fieldset>
	);
}
