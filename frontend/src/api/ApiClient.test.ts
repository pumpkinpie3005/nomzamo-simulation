import { ApiClient } from "./ApiClient";
import { ApiError } from "./ApiError";

function fakeFetch(status: number, body: unknown) {
	return vi.fn(async () => new Response(status === 204 ? null : JSON.stringify(body), { status }));
}

describe("ApiClient", () => {
	it("asks for a job by id and returns what the server said", async () => {
		const fetcher = fakeFetch(200, { job_id: "j1", status: "done", message: "", run_id: "r1", error: null });
		const job = await new ApiClient("http://x/", fetcher).getJob("j1");

		expect(job.run_id).toBe("r1");
		expect(fetcher).toHaveBeenCalledWith("http://x/jobs/j1", { method: "GET", headers: undefined, body: undefined });
	});

	it("lists the projects that have saved runs", async () => {
		const fetcher = fakeFetch(200, [{ project: "Nomzamo", run_count: 2 }]);
		const projects = await new ApiClient("http://x", fetcher).listProjects();

		expect(projects).toEqual([{ project: "Nomzamo", run_count: 2 }]);
		expect(fetcher).toHaveBeenCalledWith("http://x/projects", { method: "GET", headers: undefined, body: undefined });
	});

	it("sends a study as JSON with a JSON header", async () => {
		const fetcher = fakeFetch(202, { job_id: "j2", status_url: "/jobs/j2" });
		await new ApiClient("http://x", fetcher).startStudy({ project: "P" });
		const [, options] = fetcher.mock.calls[0] as unknown as [string, RequestInit];

		expect(options.method).toBe("POST");
		expect(options.body).toBe('{"project":"P"}');
		expect(options.headers).toEqual({ "Content-Type": "application/json" });
	});

	it("turns a refusal into an ApiError carrying the sentence", async () => {
		const client = new ApiClient("http://x", fakeFetch(404, { detail: "There is no saved run with the id q." }));

		await expect(client.getRun("q")).rejects.toMatchObject({ status: 404, message: "There is no saved run with the id q." });
		await expect(client.getRun("q")).rejects.toBeInstanceOf(ApiError);
	});

	it("starts the zip of every house with a POST to the run", async () => {
		const fetcher = fakeFetch(202, { job_id: "j3", status_url: "/jobs/j3" });
		await new ApiClient("http://x", fetcher).startHouseFiles("r 1");

		expect(fetcher).toHaveBeenCalledWith("http://x/runs/r%201/houses", { method: "POST", headers: undefined, body: undefined });
	});

	it("keeps a list of reasons as text and falls back when the body is not JSON", async () => {
		const reasons = new ApiClient("http://x", fakeFetch(422, { detail: [{ msg: "bad" }] }));
		const broken = new ApiClient("http://x", vi.fn(async () => new Response("oops", { status: 500 })));

		await expect(reasons.startStudy({})).rejects.toThrow('[{"msg":"bad"}]');
		await expect(broken.health()).rejects.toThrow("The server answered 500.");
	});

	it("returns nothing for a 204 delete and encodes ids and project names", async () => {
		const fetcher = fakeFetch(204, null);
		const client = new ApiClient("http://x", fetcher);

		await expect(client.deleteRun("a b")).resolves.toBeUndefined();
		const calls = fetcher.mock.calls as unknown as [string, RequestInit][];

		expect(calls[0][0]).toBe("http://x/runs/a%20b");
		expect(client.reportUrl("r/1")).toBe("http://x/runs/r%2F1/report.xlsx");
		expect(client.houseFilesUrl("r/1")).toBe("http://x/runs/r%2F1/houses.zip");
	});

	it("renames with a JSON body and lists runs of a project", async () => {
		const fetcher = fakeFetch(200, []);
		const client = new ApiClient("http://x", fetcher);
		await client.renameRun("r", "New");
		await client.listRuns("My project");
		const calls = fetcher.mock.calls as unknown as [string, RequestInit][];

		expect(calls[0][1].body).toBe('{"name":"New"}');
		expect(calls[1][0]).toBe("http://x/projects/My%20project/runs");
	});
});

describe("ApiClient cancelJob", () => {
	it("posts to the job's cancel address and returns the job as it stands", async () => {
		const fetcher = fakeFetch(200, { job_id: "j9", status: "running", message: "Stopping the study.", run_id: null, error: null });
		const job = await new ApiClient("http://x", fetcher).cancelJob("j 9");
		const calls = fetcher.mock.calls as unknown as [string, RequestInit][];

		expect(calls[0][0]).toBe("http://x/jobs/j%209/cancel");
		expect(calls[0][1].method).toBe("POST");
		expect(job.message).toBe("Stopping the study.");
	});
});
