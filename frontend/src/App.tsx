import { useState } from "react";
import { StepNav } from "./StepNav";
import { STEPS, type StepId } from "./steps";

// The page shell: a title, the step buttons and the hint of the current step.
export function App() {
	const [current, setCurrent] = useState<StepId>(STEPS[0].id);
	const step = STEPS.find((candidate) => candidate.id === current) ?? STEPS[0];

	return (
		<main className="page">
			<h1>Nomzamo microgrid simulator</h1>
			<StepNav current={current} onChoose={setCurrent} />
			<section aria-live="polite">
				<h2>{step.title}</h2>
				<p>{step.hint}</p>
			</section>
		</main>
	);
}
