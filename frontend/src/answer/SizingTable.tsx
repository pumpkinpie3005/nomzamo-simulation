import type { SizingView } from "./answerView";

interface Props {
	sizing: SizingView[];
}

// What each kind of house needs on its own and what it needs once linked.
export function SizingTable({ sizing }: Props) {
	return (
		<table aria-label="Equipment per kind of house">
			<thead>
				<tr>
					<th>Kind of house</th>
					<th>Houses</th>
					<th>Panel alone (W)</th>
					<th>Panel linked (W)</th>
					<th>Battery alone (Wh)</th>
					<th>Battery linked (Wh)</th>
				</tr>
			</thead>
			<tbody>
				{sizing.map((row) => (
					<tr key={row.cohort}>
						<td>{row.cohort}</td>
						<td>{row.houseCount}</td>
						<td>{row.standalonePanelWatts}</td>
						<td>{row.linkedPanelWatts}</td>
						<td>{row.standaloneBatteryWattHours}</td>
						<td>{row.linkedBatteryWattHours}</td>
					</tr>
				))}
			</tbody>
		</table>
	);
}
