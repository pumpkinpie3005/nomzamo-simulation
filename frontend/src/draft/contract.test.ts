import contract from "../../../backend/tests/fixtures/frontend_request.json";
import { gridHouses } from "./houses";
import { newDraft } from "./newDraft";
import { toRequest } from "./toRequest";

// The same file is read by backend/tests/test_frontend_contract.py, which checks the API accepts it.
describe("the request the page sends", () => {
	it("is exactly the request the backend contract file holds", () => {
		const draft = {
			...newDraft(),
			houseCount: 4,
			dayCount: 2,
			houses: gridHouses(4),
			layouts: [
				{ name: "star", kind: "star" as const, links: null },
				{ name: "mine", kind: "drawn" as const, links: [[0, 1], [1, 3]] as [number, number][] },
			],
		};

		expect(JSON.parse(JSON.stringify(toRequest(draft, "Nomzamo", "first look")))).toEqual(contract);
	});
});
