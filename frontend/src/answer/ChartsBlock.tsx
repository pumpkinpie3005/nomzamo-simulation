import type { AnswerView } from "./answerView";
import { BarsChart } from "./BarsChart";
import { batteryBars, costBars, panelBars } from "./chartData";

interface Props {
	view: AnswerView;
}

const ALONE_AND_LINKED = [
	{ key: "alone", name: "Each house alone" },
	{ key: "linked", name: "Linked" },
];

// The three pictures: cost of each option, then panel and battery per kind of house.
export function ChartsBlock({ view }: Props) {
	return (
		<div>
			<BarsChart title="Cost per year (rand)" rows={costBars(view)} labelKey="name" valueKeys={[{ key: "randPerYear", name: "Rand a year" }]} />
			{view.sizing.length > 0 ? (
				<>
					<BarsChart title="Panel size per house (W)" rows={panelBars(view)} labelKey="cohort" valueKeys={ALONE_AND_LINKED} />
					<BarsChart title="Battery size per house (Wh)" rows={batteryBars(view)} labelKey="cohort" valueKeys={ALONE_AND_LINKED} />
				</>
			) : null}
		</div>
	);
}
