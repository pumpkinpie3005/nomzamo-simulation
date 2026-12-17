import { useCallback } from "react";
import type { ApiClient } from "../api/ApiClient";
import { FileJobButton } from "./FileJobButton";

interface Props {
	runId: string;
	client: Pick<ApiClient, "startHouseFiles" | "getJob" | "houseFilesUrl">;
}

const WORDS = {
	button: "Make the zip of every house",
	working: "Writing one file for every house. This repeats the study and can take a few minutes.",
	link: "Download the zip of every house",
	failure: "The house files could not be made",
};

// The hours of every house as separate CSV files in one zip, for people who want more than the Excel sample.
export function HouseFilesButton({ runId, client }: Props) {
	const start = useCallback(() => client.startHouseFiles(runId), [client, runId]);

	return <FileJobButton client={client} start={start} downloadUrl={client.houseFilesUrl(runId)} words={WORDS} />;
}
