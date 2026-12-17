// The wizard steps in order. Later tasks fill each one in.
export const STEPS = [
	{ id: "community", title: "Community", hint: "Name the village and say how many households it has." },
	{ id: "households", title: "Households", hint: "Choose the share of each kind of household and how different they are." },
	{ id: "network", title: "Network", hint: "Pick or draw how the houses could be linked." },
	{ id: "prices", title: "Prices", hint: "Check the costs and tariffs." },
	{ id: "run", title: "Run", hint: "Start the study and watch its progress." },
	{ id: "answer", title: "Answer", hint: "Read the answer and download the Excel report." },
	{ id: "history", title: "Past runs", hint: "Open, rename or delete the runs saved for a project." },
] as const;

export type StepId = (typeof STEPS)[number]["id"];
