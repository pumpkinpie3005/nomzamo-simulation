import { STEPS, type StepId } from "./steps";

interface StepNavProps {
	current: StepId;
	onChoose: (id: StepId) => void;
}

// A row of numbered buttons; the current step is marked for screen readers too.
export function StepNav({ current, onChoose }: StepNavProps) {
	return (
		<nav aria-label="Steps" className="step-nav">
			{STEPS.map((step, position) => (
				<button
					key={step.id}
					type="button"
					aria-current={step.id === current ? "step" : undefined}
					onClick={() => onChoose(step.id)}
				>
					<span className="step-number">{position + 1}</span> {step.title}
				</button>
			))}
		</nav>
	);
}
