import { kwh, percent, rand } from "./formatNumbers";

describe("formatNumbers", () => {
	it("shows money in rand with one decimal", () => {
		expect(rand(611.0014)).toBe("R611.0");
	});

	it("says a missing cost in words", () => {
		expect(rand(null)).toBe("not available");
	});

	it("shows energy in kWh", () => {
		expect(kwh(0.06106)).toBe("0.1 kWh");
	});

	it("shows a fraction as a percentage", () => {
		expect(percent(0.05636)).toBe("5.6%");
		expect(percent(0)).toBe("0.0%");
	});
});
