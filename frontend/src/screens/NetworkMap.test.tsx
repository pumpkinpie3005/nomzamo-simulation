import { render, screen } from "@testing-library/react";
import { gridHouses } from "../draft/houses";
import { NetworkMap } from "./NetworkMap";

describe("NetworkMap", () => {
	it("says when there is nothing to show yet", () => {
		render(<NetworkMap houses={[]} layouts={[]} />);

		expect(screen.getByText("The map appears when the houses have places.")).toBeInTheDocument();
	});

	it("draws a map region with a dot for every house and a line for every cable", () => {
		const layouts = [{ name: "m", kind: "drawn" as const, links: [[0, 1], [1, 2]] as [number, number][] }];
		const { container } = render(<NetworkMap houses={gridHouses(4)} layouts={layouts} />);

		expect(screen.getByRole("img", { name: "Map of the houses and drawn cables" })).toBeInTheDocument();
		expect(container.querySelectorAll("path.leaflet-interactive")).toHaveLength(4 + 2);
	});
});
