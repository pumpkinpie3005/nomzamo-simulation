import { Bar, BarChart, CartesianGrid, Legend, Tooltip, XAxis, YAxis } from "recharts";
import { BAR_COLOURS, CHART_HEIGHT_PIXELS, CHART_WIDTH_PIXELS, LEGEND_TEXT_COLOUR } from "../defaults";

interface Props {
	title: string;
	rows: object[]; // plain rows; each value key names a number in them
	labelKey: string;
	valueKeys: { key: string; name: string }[];
}

// One reusable bar chart: a title, a label on the bottom axis and one bar per value key.
export function BarsChart({ title, rows, labelKey, valueKeys }: Props) {
	return (
		<figure aria-label={title}>
			<figcaption>{title}</figcaption>
			<BarChart width={CHART_WIDTH_PIXELS} height={CHART_HEIGHT_PIXELS} data={rows}>
				<CartesianGrid strokeDasharray="3 3" />
				<XAxis dataKey={labelKey} />
				<YAxis />
				<Tooltip />
				{valueKeys.length > 1 ? <Legend formatter={(name) => <span style={{ color: LEGEND_TEXT_COLOUR }}>{name}</span>} /> : null}
				{valueKeys.map(({ key, name }, position) => (
					<Bar key={key} dataKey={key} name={name} fill={BAR_COLOURS[position % BAR_COLOURS.length]} />
				))}
			</BarChart>
		</figure>
	);
}
