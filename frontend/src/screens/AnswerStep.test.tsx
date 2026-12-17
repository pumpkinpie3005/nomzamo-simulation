import { render, screen } from "@testing-library/react";
import saved from "../../../backend/tests/fixtures/frontend_summary.json";
import { AnswerStep } from "./AnswerStep";

function clientReturning(summary: unknown) {
	return {
		getRun: vi.fn().mockResolvedValue({ run_id: "r1", project: "p", name: "n", created_at: "", software_version: "", settings: {}, summary }),
		startReport: vi.fn(),
		getJob: vi.fn(),
		reportUrl: (runId: string) => `http://x/runs/${runId}/report.xlsx`,
	};
}

describe("AnswerStep", () => {
	it("asks for a study first when no run has finished", () => {
		render(<AnswerStep runId={null} client={clientReturning(saved)} />);

		expect(screen.getByText("Run a study first.")).toBeInTheDocument();
	});

	it("shows the headline, tables, charts, check and the report button for a saved run", async () => {
		const client = clientReturning(saved);
		render(<AnswerStep runId="r1" client={client} />);

		expect(screen.getByText("Loading the saved run.")).toBeInTheDocument();
		expect(await screen.findByText(/^Linking does not pay/)).toBeInTheDocument();
		expect(client.getRun).toHaveBeenCalledWith("r1");
		expect(screen.getByRole("table", { name: "Layouts compared" })).toBeInTheDocument();
		expect(screen.getByRole("table", { name: "Equipment per kind of house" })).toBeInTheDocument();
		expect(screen.getByRole("figure", { name: "Cost per year (rand)" })).toBeInTheDocument();
		expect(screen.getByRole("list", { name: "Hour-by-hour check" })).toBeInTheDocument();
		expect(screen.getByRole("button", { name: "Make the Excel report" })).toBeInTheDocument();
	});

	it("says in a sentence when the run cannot be loaded", async () => {
		const client = clientReturning(saved);
		client.getRun.mockRejectedValue(new Error("There is no saved run with the id r1."));
		render(<AnswerStep runId="r1" client={client} />);

		expect(await screen.findByRole("alert")).toHaveTextContent("The saved run could not be shown: There is no saved run with the id r1.");
	});
});
