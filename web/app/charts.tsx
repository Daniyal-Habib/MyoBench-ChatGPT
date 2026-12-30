"use client";
import { useState, useRef, type ReactNode } from "react";
import { Download } from "lucide-react";
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ScatterChart,
  Scatter,
  LineChart,
  Line,
  PieChart,
  Pie,
  Cell,
} from "recharts";
import { fmt, download, Empty, type Benchmark, useApp } from "./lib";
export const palette = [
  "#5855db",
  "#1faaa0",
  "#ec994b",
  "#5496e0",
  "#be6acd",
  "#90bb71",
];
export function Figure({
  title,
  source,
  children,
}: {
  title: string;
  source: string;
  children: ReactNode;
}) {
  const ref = useRef<HTMLElement>(null);
  function save(png: boolean) {
    const svg = ref.current?.querySelector("svg:not(.lucide)");
    if (!svg) return;
    const clone = svg.cloneNode(true) as SVGSVGElement;
    const { width, height } = svg.getBoundingClientRect();
    const nodes = svg.querySelectorAll("*");
    clone.querySelectorAll("*").forEach((el, i) => {
      const style = getComputedStyle(nodes[i]);
      for (const k of [
        "fill",
        "stroke",
        "font-size",
        "font-weight",
        "color",
        "opacity",
      ])
        el.setAttribute(k, style.getPropertyValue(k));
    });
    clone.setAttribute("width", String(width));
    clone.setAttribute("height", String(height));
    const outer = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    outer.setAttribute("width", String(width + 32));
    outer.setAttribute("height", String(height + 90));
    outer.setAttribute(
      "style",
      "font:13px sans-serif;background:" +
        getComputedStyle(document.body).backgroundColor,
    );
    clone.setAttribute("x", "16");
    clone.setAttribute("y", "40");
    outer.append(clone);
    [title, source].forEach((s, i) => {
      const text = document.createElementNS(outer.namespaceURI, "text");
      text.textContent = s;
      text.setAttribute("x", "16");
      text.setAttribute("y", String(i ? height + 66 : 24));
      text.setAttribute("fill", getComputedStyle(document.body).color);
      outer.append(text);
    });
    const blob = new Blob([new XMLSerializer().serializeToString(outer)], {
      type: "image/svg+xml;charset=utf-8",
    });
    if (!png) {
      download(title + ".svg", blob);
      return;
    }
    const img = new Image();
    img.onload = () => {
      const c = document.createElement("canvas");
      c.width = img.width * 2;
      c.height = img.height * 2;
      c.getContext("2d")?.drawImage(img, 0, 0, c.width, c.height);
      c.toBlob((b) => b && download(title + ".png", b));
      URL.revokeObjectURL(img.src);
    };
    img.src = URL.createObjectURL(blob);
  }
  return (
    <figure ref={ref} aria-label={title}>
      {children}
      <figcaption>
        <span>{source}</span>
        <details>
          <summary aria-label={"Export " + title}>
            <Download size={14} />
          </summary>
          <div className="menu">
            <button onClick={() => save(false)}>SVG</button>
            <button onClick={() => save(true)}>PNG</button>
          </div>
        </details>
      </figcaption>
    </figure>
  );
}
export function Forest({
  data,
  limit,
  hover,
  setHover,
}: {
  data: Benchmark;
  limit?: number;
  hover?: string;
  setHover?: (k: string) => void;
}) {
  const { inspect } = useApp(),
    [hot, set] = useState(""),
    rows = data.rows.filter((r) => r.ci).slice(0, limit);
  if (!rows.length)
    return (
      <Empty>
        Independent event counts are unavailable. No intervals calculated.
      </Empty>
    );
  const h = rows.length * 33 + 32;
  return (
    <Figure
      title={
        data.source.title +
        " • " +
        fmt(data.level * 100) +
        "% " +
        data.method +
        " CI"
      }
      source={
        data.source.gene +
        " · " +
        data.source.locator +
        " · " +
        (data.method === "wilson" ? "Wilson" : "Exact") +
        " intervals · % of participants" +
        (limit && data.rows.length > rows.length
          ? " · " + rows.length + " of " + data.rows.length + " endpoints"
          : "")
      }
    >
      <div className="forest">
        <svg
          viewBox={"0 0 570 " + h}
          width="100%"
          role="img"
          aria-label="Event rates with calculated confidence intervals"
        >
          {[0, 20, 40, 60, 80, 100].map((x) => (
            <g key={x}>
              <line
                x1={166 + 3.2 * x}
                x2={166 + 3.2 * x}
                y1={0}
                y2={h - 30}
                stroke="var(--line)"
                strokeDasharray="3 4"
              />
              <text
                x={166 + 3.2 * x}
                y={h - 9}
                textAnchor="middle"
                fill="var(--muted)"
                fontSize="11"
              >
                {x}%
              </text>
            </g>
          ))}
          {rows.map((r, i) => {
            const active = (hover || hot) === r.label;
            const show = () =>
              inspect(r.label, {
                method: "100 × events / n",
                interval: data.method,
                level: data.level,
                observation: data.source.rows.find((x) => x.label === r.label),
                derived: r,
                source: data.source.source,
                locator: data.source.locator,
                assumptions: data.source.assumptions,
              });
            return (
              <g
                key={r.label}
                transform={"translate(0," + (17 + i * 33) + ")"}
                onMouseEnter={() => {
                  set(r.label);
                  setHover?.(r.label);
                }}
                onMouseLeave={() => {
                  set("");
                  setHover?.("");
                }}
                role="button"
                aria-label={"Inspect " + r.label}
                tabIndex={0}
                onKeyDown={(e) => {
                  if (e.key === "Enter" || e.key === " ") {
                    e.preventDefault();
                    show();
                  }
                }}
                onClick={show}
                style={{ cursor: "pointer" }}
              >
                <title>
                  {r.label} • {r.events}/{r.n} • {fmt(r.reproduced)}% [
                  {r.ci?.map((x) => fmt(x)).join(", ")}]
                </title>
                <rect
                  x="0"
                  y="-15"
                  width="570"
                  height="30"
                  rx="4"
                  fill={active ? "var(--soft)" : "transparent"}
                />
                <text y={4} fontSize="12" fill="var(--fg)">
                  {r.label.length > 23 ? r.label.slice(0, 22) + "…" : r.label}
                </text>
                <line
                  x1={166 + r.ci![0] * 3.2}
                  x2={166 + r.ci![1] * 3.2}
                  stroke="var(--accent)"
                  strokeWidth="2"
                />
                {r.ci!.map((x) => (
                  <line
                    key={x}
                    x1={166 + x * 3.2}
                    x2={166 + x * 3.2}
                    y1="-5"
                    y2="5"
                    stroke="var(--accent)"
                    strokeWidth="1.6"
                  />
                ))}
                <circle
                  cx={166 + r.reproduced! * 3.2}
                  r={active ? 6 : 5}
                  fill="var(--accent)"
                  stroke="var(--panel)"
                  strokeWidth="1.3"
                />
                <text
                  x="568"
                  textAnchor="end"
                  y="4"
                  fontFamily="monospace"
                  fontSize="12"
                  fill="var(--fg)"
                >
                  {fmt(r.reproduced, 1)}%
                </text>
              </g>
            );
          })}
        </svg>
      </div>
    </Figure>
  );
}
export function Donut({
  values,
}: {
  values: { name: string; value: number }[];
}) {
  const n = values.reduce((a, b) => a + b.value, 0);
  return (
    <div className="donut">
      <div className="middle">
        <b>{n}</b>
        <small>Extracts</small>
      </div>
      <ResponsiveContainer width="100%" height={158}>
        <PieChart>
          <Pie
            data={values}
            dataKey="value"
            nameKey="name"
            innerRadius={54}
            outerRadius={76}
            paddingAngle={2}
            stroke="none"
            startAngle={90}
            endAngle={-270}
            isAnimationActive={false}
          >
            {values.map((x, i) => (
              <Cell key={x.name} fill={palette[i % palette.length]} />
            ))}
          </Pie>
          <Tooltip />
        </PieChart>
      </ResponsiveContainer>
    </div>
  );
}
type Point = { x: number | string; y: number; name?: string; color?: string };
export function Plot({
  data,
  x,
  y,
  type = "scatter",
  title,
  source,
}: {
  data: Point[];
  x: string;
  y: string;
  type?: "scatter" | "line" | "bar";
  title: string;
  source: string;
}) {
  if (!data.length) return <Empty>No eligible measurements</Empty>;
  const Chart =
    type === "bar" ? BarChart : type === "line" ? LineChart : ScatterChart;
  return (
    <Figure title={title} source={source}>
      <div className="plot">
        <ResponsiveContainer width="100%" height={260}>
          <Chart
            data={data}
            margin={{ bottom: 22, top: 12, left: 18, right: 24 }}
          >
            <CartesianGrid stroke="var(--line)" strokeDasharray="3 4" />
            <XAxis
              type={type === "bar" ? "category" : "number"}
              dataKey="x"
              name={x}
              tick={{ fontSize: 11 }}
              label={{ value: x, position: "bottom", fontSize: 12 }}
            />
            <YAxis
              dataKey="y"
              name={y}
              tick={{ fontSize: 11 }}
              label={{
                value: y,
                angle: -90,
                position: "insideLeft",
                fontSize: 12,
              }}
            />
            <Tooltip
              content={({ payload }) => {
                const p = payload?.[0]?.payload as Point;
                return p ? (
                  <div className="tip">
                    {p.name}
                    <br />
                    {x} {fmt(p.x)}
                    <br />
                    {y} {fmt(p.y)}
                  </div>
                ) : null;
              }}
            />
            {type === "bar" ? (
              <Bar dataKey="y" fill={palette[0]} isAnimationActive={false} />
            ) : type === "line" ? (
              <Line
                dataKey="y"
                stroke={palette[0]}
                dot={false}
                isAnimationActive={false}
              />
            ) : (
              <Scatter data={data} fill={palette[0]} isAnimationActive={false}>
                {data.map((p, i) => (
                  <Cell key={i} fill={p.color || palette[0]} />
                ))}
              </Scatter>
            )}
          </Chart>
        </ResponsiveContainer>
      </div>
    </Figure>
  );
}
