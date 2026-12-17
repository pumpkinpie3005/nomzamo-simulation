import { fireEvent, render, screen } from "@testing-library/react";
import { newDraft } from "../draft/newDraft";
import { PRICE_FIELDS } from "../draft/priceFields";
import { PricesStep } from "./PricesStep";

describe("PricesStep", () => {
	it("shows every price with its unit and its placeholder note", () => {
		render(<PricesStep draft={newDraft()} onChange={() => {}} />);

		expect(screen.getAllByRole("spinbutton")).toHaveLength(PRICE_FIELDS.length);
		expect(screen.getByLabelText("Price of solar energy")).toHaveValue(2);
		expect(screen.getByLabelText("Discount rate")).toHaveAccessibleDescription(/Placeholder/);
		expect(screen.getAllByText("R/kWh")).toHaveLength(3);
		expect(screen.getByText("Equipment costs")).toBeInTheDocument();
	});

	it("sends back a changed copy when a tariff, a cost or the target is edited", () => {
		const onChange = vi.fn();
		render(<PricesStep draft={newDraft()} onChange={onChange} />);
		fireEvent.change(screen.getByLabelText("Network fee"), { target: { value: "0.8" } });
		fireEvent.change(screen.getByLabelText("Battery lifetime"), { target: { value: "12" } });
		fireEvent.change(screen.getByLabelText("Allowed unserved demand"), { target: { value: "3" } });

		expect(onChange.mock.calls[0][0].tariffs.networkFeeRandPerKilowattHour).toBe(0.8);
		expect(onChange.mock.calls[1][0].costs.batteryLifetimeYears).toBe(12);
		expect(onChange.mock.calls[2][0].allowedUnmetPercent).toBe(3);
	});

	it("lets the person choose the bus voltage in the Network group", () => {
		const onChange = vi.fn();
		render(<PricesStep draft={newDraft()} onChange={onChange} />);
		fireEvent.change(screen.getByLabelText("Bus voltage"), { target: { value: "48" } });

		expect(screen.getByText("Network")).toBeInTheDocument();
		expect(screen.getByLabelText("Bus voltage")).toHaveValue(12);
		expect(onChange.mock.calls[0][0].busVoltageVolts).toBe(48);
	});

	it("turns the no-house-worse-off rule off and on", () => {
		const onChange = vi.fn();
		render(<PricesStep draft={newDraft()} onChange={onChange} />);
		const box = screen.getByLabelText("No house worse off than standing alone");

		expect(box).toBeChecked();
		fireEvent.click(box);
		expect(onChange.mock.calls[0][0].noHouseWorseOff).toBe(false);
	});
});
