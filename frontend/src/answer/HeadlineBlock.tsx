import type { AnswerView } from "./answerView";
import { rand } from "./formatNumbers";

interface Props {
	view: AnswerView;
}

// The plain answer first, then what the engineer should double-check.
export function HeadlineBlock({ view }: Props) {
	const { cost } = view;

	return (
		<div>
			<p className="headline">{view.headline}</p>
			<p>
				Upgrading each house on its own costs {rand(cost.standaloneRandPerYear)} a year.
				{cost.bestLayout === null ? " No layout could be built." : ` The best linked layout (${cost.bestLayout}) costs ${rand(cost.bestTotalRandPerYear)} a year.`}
			</p>
			{view.warnings.length > 0 ? (
				<ul role="alert" aria-label="Warnings">
					{view.warnings.map((warning) => (
						<li key={warning}>{warning}</li>
					))}
				</ul>
			) : null}
		</div>
	);
}
