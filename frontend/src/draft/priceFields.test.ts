import { newDraft } from "./newDraft";
import { PRICE_FIELDS, priceProblems, valueOf, withValue } from "./priceFields";

const field = (key: string) => PRICE_FIELDS.find((candidate) => candidate.key === key)!;

describe("price fields", () => {
	it("reads and writes each value in the right part of the draft without touching the rest", () => {
		const draft = newDraft();
		const changed = withValue(withValue(withValue(draft, field("networkFeeRandPerKilowattHour"), 0.9), field("pvLifetimeYears"), 15), field("allowedUnmetPercent"), 8);

		expect(valueOf(changed, field("networkFeeRandPerKilowattHour"))).toBe(0.9);
		expect(changed.tariffs.solarRandPerKilowattHour).toBe(draft.tariffs.solarRandPerKilowattHour);
		expect(changed.costs.pvLifetimeYears).toBe(15);
		expect(changed.costs.batteryLifetimeYears).toBe(10);
		expect(changed.allowedUnmetPercent).toBe(8);
		expect(draft.allowedUnmetPercent).toBe(5);
	});

	it("every field has a unit and a placeholder note, and every starting value is allowed", () => {
		expect(PRICE_FIELDS.every((candidate) => candidate.unit !== "" && candidate.note.includes("Placeholder"))).toBe(true);
		expect(PRICE_FIELDS.map((candidate) => valueOf(newDraft(), candidate)).every(Number.isFinite)).toBe(true);
		expect(priceProblems(newDraft())).toEqual([]);
	});
});

describe("priceProblems", () => {
	it("refuses a negative price, a zero lifetime and a target above 100 in plain words", () => {
		let draft = withValue(newDraft(), field("solarRandPerKilowattHour"), -1);
		draft = withValue(draft, field("batteryLifetimeYears"), 0);
		draft = withValue(draft, field("allowedUnmetPercent"), 120);

		expect(priceProblems(draft)).toEqual([
			"The price of solar energy cannot be below 0.",
			"The battery lifetime must be more than 0.",
			"The allowed unserved demand cannot be above 100.",
		]);
	});

	it("accepts zero for prices, the discount rate and the target, and exactly 100 for the target", () => {
		let draft = withValue(newDraft(), field("networkFeeRandPerKilowattHour"), 0);
		draft = withValue(draft, field("discountPercent"), 0);
		draft = withValue(draft, field("allowedUnmetPercent"), 0);

		expect(priceProblems(draft)).toEqual([]);
		expect(priceProblems(withValue(draft, field("allowedUnmetPercent"), 100))).toEqual([]);
	});

	it("refuses a number that is not finite", () => {
		expect(priceProblems(withValue(newDraft(), field("pvRandPerWatt"), Number.NaN))).toEqual(["The solar panel cost cannot be below 0."]);
	});
});

describe("bus voltage", () => {
	it("starts at 12 V, is read and written in the draft, and is shown as a number of volts", () => {
		const changed = withValue(newDraft(), field("busVoltageVolts"), 48);

		expect(valueOf(newDraft(), field("busVoltageVolts"))).toBe(12);
		expect(changed.busVoltageVolts).toBe(48);
		expect(changed.allowedUnmetPercent).toBe(5);
		expect(field("busVoltageVolts").unit).toBe("V");
	});

	it("refuses zero volts and anything above the 50 V extra-low limit, and accepts 24 and 50", () => {
		const check = (volts: number) => priceProblems(withValue(newDraft(), field("busVoltageVolts"), volts));

		expect(check(0)).toEqual(["The bus voltage must be more than 0."]);
		expect(check(60)).toEqual(["The bus voltage cannot be above 50."]);
		expect(check(24)).toEqual([]);
		expect(check(50)).toEqual([]);
	});
});

