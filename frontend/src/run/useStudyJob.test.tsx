import { act, renderHook } from "@testing-library/react";
import { ApiError } from "../api/ApiError";
import type { JobView } from "../api/types";
import { useStudyJob } from "./useStudyJob";

const job = (status: JobView["status"], extra: Partial<JobView> = {}): JobView => ({
	job_id: "j", status, message: "", run_id: null, error: null, ...extra,
});

function fakeClient(jobs: JobView[]) {
	const getJob = vi.fn();
	jobs.forEach((view) => getJob.mockResolvedValueOnce(view));
	return { startStudy: vi.fn().mockResolvedValue({ job_id: "j", status_url: "/jobs/j" }), getJob, cancelJob: vi.fn().mockResolvedValue(job("running")) };
}

beforeEach(() => vi.useFakeTimers());
afterEach(() => vi.useRealTimers());

describe("useStudyJob", () => {
	it("starts idle", () => {
		const { result } = renderHook(() => useStudyJob(fakeClient([]), 1000));

		expect(result.current.state).toEqual({ phase: "idle" });
	});

	it("shows the job's message while it runs, asks again after the wait, and ends with the run id", async () => {
		const client = fakeClient([job("running", { message: "Building the village." }), job("done", { run_id: "r1" })]);
		const { result } = renderHook(() => useStudyJob(client, 1000));
		await act(async () => {
			void result.current.start({ any: "request" });
			await vi.advanceTimersByTimeAsync(0);
		});

		expect(client.startStudy).toHaveBeenCalledWith({ any: "request" });
		expect(result.current.state).toEqual({ phase: "running", message: "Building the village." });
		expect(client.getJob).toHaveBeenCalledTimes(1);
		await act(async () => {
			await vi.advanceTimersByTimeAsync(999);
		});
		expect(client.getJob).toHaveBeenCalledTimes(1);
		await act(async () => {
			await vi.advanceTimersByTimeAsync(1);
		});

		expect(result.current.state).toEqual({ phase: "done", runId: "r1" });
	});

	it("reports the reason when the job fails, and a fallback when it gives none", async () => {
		const client = fakeClient([job("failed", { error: "ValueError: bad" })]);
		const { result } = renderHook(() => useStudyJob(client, 1000));
		await act(async () => {
			void result.current.start({});
			await vi.advanceTimersByTimeAsync(0);
		});
		expect(result.current.state).toEqual({ phase: "failed", error: "ValueError: bad" });

		const bare = fakeClient([job("failed")]);
		const second = renderHook(() => useStudyJob(bare, 1000));
		await act(async () => {
			void second.result.current.start({});
			await vi.advanceTimersByTimeAsync(0);
		});
		expect(second.result.current.state).toEqual({ phase: "failed", error: "The study failed." });
	});

	it("shows the sentence the API refused with, for example a 422", async () => {
		const client = { startStudy: vi.fn().mockRejectedValue(new ApiError(422, "The settings say 4 houses but 3 were given.")), getJob: vi.fn(), cancelJob: vi.fn() };
		const { result } = renderHook(() => useStudyJob(client, 1000));
		await act(async () => {
			void result.current.start({});
			await vi.advanceTimersByTimeAsync(0);
		});

		expect(result.current.state).toEqual({ phase: "failed", error: "The settings say 4 houses but 3 were given." });
		expect(client.getJob).not.toHaveBeenCalled();
	});

	it("stops asking once the page is gone", async () => {
		const client = fakeClient([job("running", { message: "m" }), job("running", { message: "m" }), job("done", { run_id: "r" })]);
		const { result, unmount } = renderHook(() => useStudyJob(client, 1000));
		await act(async () => {
			void result.current.start({});
			await vi.advanceTimersByTimeAsync(0);
		});
		unmount();
		await vi.advanceTimersByTimeAsync(5000);

		expect(client.getJob).toHaveBeenCalledTimes(1);
	});

	it("asks the server to stop the job by its id and ends as cancelled when the job says so", async () => {
		const client = fakeClient([job("running", { message: "Sizing." }), job("running", { message: "Stopping the study." }), job("cancelled")]);
		const { result } = renderHook(() => useStudyJob(client, 1000));
		await act(async () => {
			void result.current.start({});
			await vi.advanceTimersByTimeAsync(0);
		});
		await act(async () => {
			await result.current.stop();
		});

		expect(client.cancelJob).toHaveBeenCalledWith("j");
		expect(result.current.state).toEqual({ phase: "running", message: "Stopping the study." });
		await act(async () => {
			await vi.advanceTimersByTimeAsync(2000);
		});

		expect(result.current.state).toEqual({ phase: "cancelled" });
	});

	it("remembers a Stop pressed before the job has an id and sends it as soon as the id arrives", async () => {
		let release: (value: { job_id: string; status_url: string }) => void = () => {};
		const client = fakeClient([job("cancelled")]);
		client.startStudy.mockReturnValue(new Promise((resolve) => (release = resolve)));
		const { result } = renderHook(() => useStudyJob(client, 1000));
		await act(async () => {
			void result.current.start({});
			await result.current.stop();
		});
		expect(client.cancelJob).not.toHaveBeenCalled();
		await act(async () => {
			release({ job_id: "late", status_url: "/jobs/late" });
			await vi.advanceTimersByTimeAsync(0);
		});

		expect(client.cancelJob).toHaveBeenCalledWith("late");
		expect(result.current.state).toEqual({ phase: "cancelled" });
	});

	it("shows the API's sentence when the stop request itself is refused", async () => {
		const client = fakeClient([job("running")]);
		client.cancelJob.mockRejectedValue(new ApiError(404, "There is no job with the id j."));
		const { result } = renderHook(() => useStudyJob(client, 1000));
		await act(async () => {
			void result.current.start({});
			await vi.advanceTimersByTimeAsync(0);
		});
		await act(async () => {
			await result.current.stop();
		});

		expect(result.current.state).toEqual({ phase: "failed", error: "There is no job with the id j." });
	});

	it("a new start forgets an earlier stop", async () => {
		const client = fakeClient([job("done", { run_id: "r1" })]);
		const { result } = renderHook(() => useStudyJob(client, 1000));
		await act(async () => {
			await result.current.stop();
			void result.current.start({});
			await vi.advanceTimersByTimeAsync(0);
		});

		expect(client.cancelJob).not.toHaveBeenCalled();
		expect(result.current.state).toEqual({ phase: "done", runId: "r1" });
	});
});
