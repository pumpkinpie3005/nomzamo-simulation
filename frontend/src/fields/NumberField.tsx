import { useId } from "react";

interface NumberFieldProps {
	label: string;
	value: number;
	onChange: (value: number) => void;
	min?: number;
	step?: number;
	unit?: string;
	note?: string;
}

// A labelled number box. An empty box counts as 0 so the page never holds NaN.
export function NumberField({ label, value, onChange, min = 0, step = 1, unit, note }: NumberFieldProps) {
	const id = useId();

	return (
		<div className="field">
			<label htmlFor={id}>{label}</label>
			<input
				id={id}
				type="number"
				value={value}
				min={min}
				step={step}
				aria-describedby={note ? `${id}-note` : undefined}
				onChange={(event) => onChange(event.target.value === "" ? 0 : Number(event.target.value))}
			/>
			{unit ? <span className="unit">{unit}</span> : null}
			{note ? (
				<small id={`${id}-note`} className="note">
					{note}
				</small>
			) : null}
		</div>
	);
}
