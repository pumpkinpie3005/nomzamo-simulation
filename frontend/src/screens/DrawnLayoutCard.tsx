import { useState } from "react";
import { addLink, removeLink } from "../draft/layouts";
import type { HouseDraft, LayoutDraft } from "../draft/types";
import { TextField } from "../fields/TextField";

interface CardProps {
	layout: LayoutDraft;
	houses: HouseDraft[];
	onChange: (layout: LayoutDraft) => void;
	onRemove: () => void;
}

// One layout the engineer draws by joining pairs of houses.
export function DrawnLayoutCard({ layout, houses, onChange, onRemove }: CardProps) {
	const [first, setFirst] = useState(0);
	const [second, setSecond] = useState(Math.min(1, houses.length - 1));
	const [problem, setProblem] = useState<string | null>(null);

	const join = () => {
		const result = addLink(layout, first, second, houses.length);
		setProblem(result.problem);
		onChange(result.layout);
	};
	const picker = (label: string, value: number, choose: (house: number) => void) => (
		<div className="field">
			<label htmlFor={`${layout.name}-${label}`}>{label}</label>
			<select id={`${layout.name}-${label}`} value={value} onChange={(event) => choose(Number(event.target.value))}>
				{houses.map((house, index) => (
					<option key={house.label} value={index}>
						{house.label}
					</option>
				))}
			</select>
		</div>
	);

	return (
		<fieldset>
			<legend>Drawn layout</legend>
			<TextField label="Layout name" value={layout.name} onChange={(name) => onChange({ ...layout, name })} />
			{picker("From house", first, setFirst)}
			{picker("To house", second, setSecond)}
			<button type="button" onClick={join}>
				Join these two houses
			</button>
			{problem !== null ? <p role="status">{problem}</p> : null}
			<ul>
				{(layout.links ?? []).map(([a, b], position) => (
					<li key={`${a}-${b}`}>
						{houses[a]?.label} to {houses[b]?.label}{" "}
						<button type="button" onClick={() => onChange(removeLink(layout, position))}>
							Remove cable {houses[a]?.label} to {houses[b]?.label}
						</button>
					</li>
				))}
			</ul>
			<button type="button" onClick={onRemove}>
				Remove layout {layout.name}
			</button>
		</fieldset>
	);
}
