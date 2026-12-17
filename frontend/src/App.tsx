import { useMemo, useState } from "react";
import { ApiClient } from "./api/ApiClient";
import { API_URL } from "./config";
import { problemsWith } from "./draft/checkDraft";
import { newDraft } from "./draft/newDraft";
import type { StudyDraft } from "./draft/types";
import { AnswerStep } from "./screens/AnswerStep";
import { CommunityStep } from "./screens/CommunityStep";
import { HistoryStep } from "./screens/HistoryStep";
import { HouseholdsStep } from "./screens/HouseholdsStep";
import { NetworkStep } from "./screens/NetworkStep";
import { PricesStep } from "./screens/PricesStep";
import { RunStep } from "./screens/RunStep";
import { StepNav } from "./StepNav";
import { STEPS, type StepId } from "./steps";

// The page shell: a title, the step buttons, the current step and any problems with the draft so far.
interface AppProps {
	client?: Pick<ApiClient, "startStudy" | "getJob" | "cancelJob" | "listProjects" | "getRun" | "startReport" | "reportUrl" | "startHouseFiles" | "houseFilesUrl" | "listRuns" | "renameRun" | "deleteRun">; // given by tests; the page makes its own client otherwise
}

export function App({ client }: AppProps) {
	const [current, setCurrent] = useState<StepId>(STEPS[0].id);
	const apiClient = useMemo(() => client ?? new ApiClient(API_URL), [client]);
	const [finishedRunId, setFinishedRunId] = useState<string | null>(null);
	const [draft, setDraft] = useState<StudyDraft>(newDraft);
	const step = STEPS.find((candidate) => candidate.id === current) ?? STEPS[0];
	const problems = problemsWith(draft);

	return (
		<main className="page">
			<h1>Nomzamo microgrid simulator</h1>
			<StepNav current={current} onChoose={setCurrent} />
			<section aria-live="polite">
				<h2>{step.title}</h2>
				<p>{step.hint}</p>
				{current === "community" ? <CommunityStep draft={draft} onChange={setDraft} /> : null}
				{current === "households" ? <HouseholdsStep draft={draft} onChange={setDraft} /> : null}
				{current === "run" ? (
					<RunStep
						draft={draft}
						client={apiClient}
						onFinished={(runId) => {
							setFinishedRunId(runId);
							setCurrent("answer");
						}}
					/>
				) : null}
				{current === "answer" ? <AnswerStep runId={finishedRunId} client={apiClient} /> : null}
				{current === "history" ? (
					<HistoryStep
						defaultProject={draft.communityName}
						client={apiClient}
						onOpen={(runId) => {
							setFinishedRunId(runId);
							setCurrent("answer");
						}}
					/>
				) : null}
				{current === "prices" ? <PricesStep draft={draft} onChange={setDraft} /> : null}
				{current === "network" ? <NetworkStep draft={draft} onChange={setDraft} /> : null}
			</section>
			{problems.length > 0 ? (
				<ul role="alert" className="problems">
					{problems.map((problem) => (
						<li key={problem}>{problem}</li>
					))}
				</ul>
			) : null}
		</main>
	);
}
