import type { ApiClient } from "../api/ApiClient";
import type { JobStarted } from "../api/types";
import { JOB_POLL_MILLISECONDS } from "../defaults";
import { useFileJob } from "./useFileJob";

interface Props {
	client: Pick<ApiClient, "getJob">;
	start: () => Promise<JobStarted>;
	downloadUrl: string;
	words: { button: string; working: string; link: string; failure: string };
}

// One button that makes a file on the server, waits, then offers the download as a plain link.
export function FileJobButton({ client, start, downloadUrl, words }: Props) {
	const { state, make } = useFileJob(client, start, JOB_POLL_MILLISECONDS);

	return (
		<div>
			<button type="button" disabled={state.phase === "making"} onClick={make}>
				{words.button}
			</button>
			{state.phase === "making" ? <p role="status">{words.working}</p> : null}
			{state.phase === "ready" ? (
				<p role="status">
					<a href={downloadUrl}>{words.link}</a>
				</p>
			) : null}
			{state.phase === "failed" ? (
				<p role="alert">
					{words.failure}: {state.error}
				</p>
			) : null}
		</div>
	);
}
