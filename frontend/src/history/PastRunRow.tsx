import { useState } from "react";
import type { RunListing } from "../api/types";

interface Props {
	run: RunListing;
	onOpen: (runId: string) => void;
	onRename: (runId: string, name: string) => void;
	onDelete: (runId: string) => void;
}

// One saved run: its name, date and headline, with Open, Rename and Delete. Delete asks once more before it goes.
export function PastRunRow({ run, onOpen, onRename, onDelete }: Props) {
	const [newName, setNewName] = useState<string | null>(null); // null when not renaming
	const [confirming, setConfirming] = useState(false);

	return (
		<li>
			{newName === null ? <strong>{run.name}</strong> : <input aria-label={`New name for ${run.name}`} value={newName} onChange={(event) => setNewName(event.target.value)} />}{" "}
			<small>{new Date(run.created_at).toLocaleString()}</small>
			{run.headline ? <p>{run.headline}</p> : null}
			<button type="button" onClick={() => onOpen(run.run_id)}>
				Open {run.name}
			</button>
			{newName === null ? (
				<button type="button" onClick={() => setNewName(run.name)}>
					Rename {run.name}
				</button>
			) : (
				<button
					type="button"
					disabled={newName.trim() === ""}
					onClick={() => {
						onRename(run.run_id, newName);
						setNewName(null);
					}}
				>
					Save the new name
				</button>
			)}
			{confirming ? (
				<>
					<button type="button" onClick={() => onDelete(run.run_id)}>
						Yes, delete {run.name}
					</button>
					<button type="button" onClick={() => setConfirming(false)}>
						Keep it
					</button>
				</>
			) : (
				<button type="button" onClick={() => setConfirming(true)}>
					Delete {run.name}
				</button>
			)}
		</li>
	);
}
