import type { SizingView } from "./answerView";
import { amount } from "./formatNumbers";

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
						<td>{amount(row.standalonePanelWatts)}</td>
						<td>{amount(row.linkedPanelWatts)}</td>
						<td>{amount(row.standaloneBatteryWattHours)}</td>
						<td>{amount(row.linkedBatteryWattHours)}</td>
					</tr>
				))}
			</tbody>
		</table>
	);
}
