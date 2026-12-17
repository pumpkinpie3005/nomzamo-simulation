import { useId } from "react";

interface TextFieldProps {
	label: string;
	value: string;
	onChange: (value: string) => void;
	type?: "text" | "date";
}

// A labelled text or date box.
export function TextField({ label, value, onChange, type = "text" }: TextFieldProps) {
	const id = useId();

	return (
		<div className="field">
			<label htmlFor={id}>{label}</label>
			<input id={id} type={type} value={value} onChange={(event) => onChange(event.target.value)} />
		</div>
	);
}
