import { useId } from "react";

interface SliderFieldProps {
	label: string;
	value: number;
	onChange: (value: number) => void;
	min: number;
	max: number;
	step: number;
	readout: string;
	lowEnd?: string;
	highEnd?: string;
}

// A labelled slider with a readout in words or units and optional end labels.
export function SliderField({ label, value, onChange, min, max, step, readout, lowEnd, highEnd }: SliderFieldProps) {
	const id = useId();

	return (
		<div className="field slider">
			<label htmlFor={id}>{label}</label>
			<input
				id={id}
				type="range"
				value={value}
				min={min}
				max={max}
				step={step}
				onChange={(event) => onChange(Number(event.target.value))}
			/>
			<output htmlFor={id}>{readout}</output>
			{lowEnd || highEnd ? (
				<span className="ends">
					<span>{lowEnd}</span>
					<span>{highEnd}</span>
				</span>
			) : null}
		</div>
	);
}
