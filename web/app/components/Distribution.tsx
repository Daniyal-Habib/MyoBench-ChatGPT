"use client";
import { useState } from "react";
import { Box, Empty, Facts, Raw, fmt, type Dataset, type Rec } from "../lib";
import { Figure, Plot, palette } from "../charts";

interface Summary {
  count: number;
  missing: number;
  mean: number;
  median: number;
  std: number;
  min: number;
  max: number;
  q1: number;
  q3: number;
  histogram: { lower: number; upper: number; count: number }[];
  ecdf: { x: number; y: number }[];
  qq: { x: number; y: number }[];
  kde: { x: number; y: number }[];
}
export interface Results {
  method: string;
  warnings: string[];
  assumptions: string[];
  columns?: Record<string, Summary>;
  intervals?: Rec[];
  pairs?: Rec[];
  statistic?: number;
  effect?: number;
  p?: number;
  effect_method?: string;
}
function Violin({
  s,
  label,
  source,
}: {
  s: Summary;
  label: string;
  source: string;
}) {
  // The server supplies the full density grid and quantiles. Mirror only
  // for display, without generating or duplicating observations.
  const grid = s.kde ?? [];
  const peak = Math.max(0, ...grid.map((p) => p.y));
  if (!peak || !(s.max > s.min))
    return (
      <Empty>
        A density requires at least three observations with variation.
      </Empty>
    );
  const x = (v: number) => 54 + (452 * (v - s.min)) / (s.max - s.min);
  const outline = (side: number) =>
    grid.map((p) => x(p.x) + "," + (84 + side * (p.y / peak) * 58));
  const title = "Violin plot · " + label;
  return (
    <Figure title={title} source={source}>
      <svg width="100%" viewBox="0 0 560 202" role="img" aria-label={title}>
        <title>
          {label} · quartiles {fmt(s.q1)}, {fmt(s.median)}, {fmt(s.q3)}
        </title>
        <polygon
          points={[...outline(-1), ...outline(1).reverse()].join(" ")}
          fill={palette[0]}
          fillOpacity={0.24}
          stroke={palette[0]}
          strokeWidth={1.5}
        />
        <line
          x1={x(s.q1)}
          x2={x(s.q3)}
          y1={84}
          y2={84}
          stroke="currentColor"
          strokeLinecap="round"
          strokeWidth={6}
        >
          <title>
            Interquartile range · {fmt(s.q1)} to {fmt(s.q3)}
          </title>
        </line>
        <circle
          cx={x(s.median)}
          cy={84}
          r={6}
          stroke="currentColor"
          strokeWidth={2}
          fill="white"
        >
          <title>Median · {fmt(s.median)}</title>
        </circle>
        {grid.map((p, i) => (
          <rect
            key={i}
            x={x(p.x) - 3.6}
            y={24}
            height={120}
            width={7.2}
            fill="transparent"
          >
            <title>
              {label} · {fmt(p.x)} · density {fmt(p.y, 6)}
            </title>
          </rect>
        ))}
        {[s.min, s.median, s.max].map((v, i) => (
          <text
            key={i}
            x={x(v)}
            y={i === 1 ? 16 : 162}
            textAnchor="middle"
            fontSize={12}
            fill="currentColor"
          >
            {fmt(v)}
          </text>
        ))}
        <text
          x={280}
          y={190}
          fill="currentColor"
          fontSize={12}
          textAnchor="middle"
        >
          Mirrored density · bar = middle 50% · dot = median
        </text>
      </svg>
      <small>
        Density shown over the observed range. Smoothness depends on the sample
        size and bandwidth.
      </small>
    </Figure>
  );
}

export function Distribution({
  s,
  name,
  d,
}: {
  s: Summary;
  name: string;
  d: Dataset;
}) {
  const [plot, set] = useState("Histogram");
  const label = name + " (" + (d.units[name] || "unit unspecified") + ")",
    source = d.name + " · n = " + s.count + " · " + s.missing + " missing";
  const values =
    plot === "Histogram"
      ? s.histogram?.map((p) => ({
          x: fmt(p.lower, 2),
          y: p.count,
          name: fmt(p.lower) + " to " + fmt(p.upper),
        }))
      : plot === "ECDF"
        ? s.ecdf
        : plot === "Q–Q"
          ? s.qq
          : s.kde;
  const pos = (n: number) => 35 + ((n - s.min) / (s.max - s.min)) * 480;
  return (
    <Box
      title={label}
      tools={
        <select
          aria-label="Distribution plot"
          value={plot}
          onChange={(e) => set(e.target.value)}
        >
          {["Histogram", "Box plot", "ECDF", "Q–Q", "Density", "Violin"].map(
            (x) => (
              <option key={x}>{x}</option>
            ),
          )}
        </select>
      }
    >
      <Facts data={{ n: s.count, mean: s.mean, median: s.median, sd: s.std }} />
      {plot === "Violin" ? (
        <Violin s={s} label={label} source={source} />
      ) : plot === "Box plot" ? (
        s.min < s.max ? (
          <Figure
            title={label}
            source={source + " · range, quartiles and median"}
          >
            <svg viewBox="0 0 550 95" width="100%">
              <line x1="35" x2="515" y1="40" y2="40" stroke="currentColor" />
              <rect
                x={pos(s.q1)}
                width={pos(s.q3) - pos(s.q1)}
                y="22"
                height="36"
                fill={palette[0]}
              />
              {[s.min, s.median, s.max].map((v, i) => (
                <g key={i}>
                  <line
                    x1={pos(v)}
                    x2={pos(v)}
                    y1="17"
                    y2="63"
                    stroke="currentColor"
                  />
                  <text
                    x={pos(v)}
                    y={i === 1 ? 13 : 81}
                    fill="currentColor"
                    textAnchor="middle"
                  >
                    {fmt(v)}
                  </text>
                </g>
              ))}
            </svg>
            <small>
              Q1 {fmt(s.q1)} · Q3 {fmt(s.q3)}
            </small>
          </Figure>
        ) : (
          <Empty>No variation</Empty>
        )
      ) : (
        <Plot
          type={
            plot === "Histogram" ? "bar" : plot === "Q–Q" ? "scatter" : "line"
          }
          title={plot}
          source={source}
          data={values || []}
          x={plot === "Q–Q" ? "Normal quantile" : label}
          y={plot === "Histogram" ? "Count" : plot === "Q–Q" ? label : plot}
        />
      )}
      <Raw title="All descriptive statistics" data={s} />
    </Box>
  );
}
