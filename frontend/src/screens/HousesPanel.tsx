import { useState } from "react";
import { gridHouses, parseHouses } from "../draft/houses";
import type { StudyDraft } from "../draft/types";

interface PanelProps {
	draft: StudyDraft;
	onChange: (draft: StudyDraft) => void;
}

// Where the houses are: pasted or uploaded text, or a sample village to try the tool.
export function HousesPanel({ draft, onChange }: PanelProps) {
	const [text, setText] = useState("");
	const [problems, setProblems] = useState<string[]>([]);

	const setHouses = (houses: StudyDraft["houses"]) => onChange({ ...draft, houses, houseCount: houses.length });
	const readText = (source: string) => {
		const parsed = parseHouses(source);
		setProblems(parsed.problems);
		if (parsed.problems.length === 0) {
			setHouses(parsed.houses);
		}
	};
	const readFile = async (file: File | undefined) => {
		if (file !== undefined) {
			const source = await file.text();
			setText(source);
			readText(source);
		}
	};

	return (
		<fieldset>
			<legend>Where are the houses?</legend>
			<p>{draft.houses.length === 0 ? "No places yet." : draft.houses.length === 1 ? "1 house has a place." : `${draft.houses.length} houses have a place.`}</p>
			<label htmlFor="houses-file">Upload a file (CSV with label, latitude, longitude)</label>
			<input id="houses-file" type="file" accept=".csv,.txt,.tsv" onChange={(event) => readFile(event.target.files?.[0])} />
			<label htmlFor="houses-text">Or paste the list here</label>
			<textarea id="houses-text" rows={5} value={text} onChange={(event) => setText(event.target.value)} />
			<button type="button" onClick={() => readText(text)}>
				Use this list
			</button>
			<button type="button" onClick={() => setHouses(gridHouses(draft.houseCount))}>
				Use a sample village of {draft.houseCount} houses
			</button>
			{problems.length > 0 ? (
				<ul role="alert">
					{problems.map((problem) => (
						<li key={problem}>{problem}</li>
					))}
				</ul>
			) : null}
		</fieldset>
	);
}
