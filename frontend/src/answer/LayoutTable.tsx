import type { LayoutView } from "./answerView";
import { rand } from "./formatNumbers";

interface Props {
	layouts: LayoutView[];
}

// One row per layout the engineer asked about, with the reason when it cannot be built.
export function LayoutTable({ layouts }: Props) {
	return (
		<table aria-label="Layouts compared">
			<thead>
				<tr>
					<th>Layout</th>
					<th>Cable</th>
					<th>Equipment (R/year)</th>
					<th>Cable (R/year)</th>
					<th>Total (R/year)</th>
				</tr>
			</thead>
			<tbody>
				{layouts.map((layout) => (
					<tr key={layout.name}>
						<td>{layout.name}</td>
						<td>{layout.buildable ? layout.cable : layout.failureReasons.join(" ")}</td>
						<td>{rand(layout.equipmentRandPerYear)}</td>
						<td>{rand(layout.cableRandPerYear)}</td>
						<td>{rand(layout.totalRandPerYear)}</td>
					</tr>
				))}
			</tbody>
		</table>
	);
}
