import { useId } from "react";
import type { ProjectListing } from "../api/types";

interface Props {
	value: string;
	projects: ProjectListing[];
	onChange: (value: string) => void;
}

// The project a run is saved under: one per community. Existing projects are offered, and a new name makes a new project.
export function ProjectField({ value, projects, onChange }: Props) {
	const id = useId();
	const existing = projects.find((candidate) => candidate.project === value);

	return (
		<div className="field">
			<label htmlFor={id}>Project (one per community)</label>
			<input id={id} list={`${id}-projects`} value={value} onChange={(event) => onChange(event.target.value)} />
			<datalist id={`${id}-projects`}>
				{projects.map((candidate) => (
					<option key={candidate.project} value={candidate.project} />
				))}
			</datalist>
			<small>{existing ? `This project has ${existing.run_count} saved run${existing.run_count === 1 ? "" : "s"}.` : "A new project is made when the study is saved."}</small>
		</div>
	);
}
