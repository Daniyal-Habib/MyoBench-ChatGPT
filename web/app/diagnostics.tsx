"use client";
import { useState } from "react";
import {
  type Benchmark,
  type Rec,
  type Study,
  fmt,
  Select,
  useApp,
  Empty,
} from "./lib";
import { Figure } from "./charts";

type Tile = { label: string; value: number | null; detail: unknown };
function Matrix({
  title,
  source,
  x,
  y,
  tiles,
}: {
  title: string;
  source: string;
  x: string[];
  y: string[];
  tiles: Tile[][];
}) {
  const { inspect } = useApp();
  const width = Math.max(x.length * 96 + 180, 510),
    cx = (width - 180) / x.length;
  return (
    <Figure title={title} source={source}>
      <div className="scroll">
        <svg
          viewBox={`0 0 ${width} ${y.length * 32 + 48}`}
          width="100%"
          style={{ minWidth: width, maxWidth: 1000 }}
          aria-label={title}
        >
          {x.map((v, j) => (
            <text
              key={j}
              textAnchor="middle"
              x={180 + (j + 0.5) * cx}
              y={24}
              fontSize={11}
              fill="currentColor"
            >
              {v.slice(0, 16)}
              <title>{v}</title>
            </text>
          ))}
          {tiles.map((line, i) => (
            <g key={i} transform={`translate(0,${34 + 32 * i})`}>
              <text x={0} y={19} fontSize={12} fill="currentColor">
                {y[i].slice(0, 25)}
                <title>{y[i]}</title>
              </text>
              {line.map((c, j) => {
                const open = () => inspect(y[i] + " · " + x[j], c.detail);
                return (
                  <g
                    key={j}
                    transform={`translate(${180 + j * cx},0)`}
                    role="button"
                    tabIndex={0}
                    onKeyDown={(e) => {
                      if (e.key === "Enter") {
                        e.preventDefault();
                        open();
                      }
                    }}
                    onClick={open}
                    style={{ cursor: "pointer" }}
                  >
                    <title>
                      {y[i]} • {x[j]} • {c.label}
                    </title>
                    <rect
                      width={cx - 3}
                      height={29}
                      rx={4}
                      fill={
                        c.value == null
                          ? "var(--line)"
                          : c.value < 0
                            ? "#dc7830"
                            : "#615bea"
                      }
                      fillOpacity={
                        c.value == null ? 1 : 0.06 + Math.abs(c.value) * 0.3
                      }
                    />
                    <text
                      x={cx / 2 - 1}
                      y={19}
                      textAnchor="middle"
                      fontSize={12}
                      fill="currentColor"
                    >
                      {c.label}
                    </text>
                  </g>
                );
              })}
            </g>
          ))}
        </svg>
      </div>
    </Figure>
  );
}
export function Correlations({
  pairs,
  source,
}: {
  pairs: Rec[];
  source: string;
}) {
  const labels = [
    ...new Set(pairs.flatMap((r) => [String(r.x), String(r.y)])),
  ].slice(0, 12);
  if (labels.length < 2) return null;
  return (
    <Matrix
      title="Correlation matrix"
      source={
        source +
        " · up to 12 columns · orange negative, violet positive · gray unavailable"
      }
      x={labels}
      y={labels}
      tiles={labels.map((y) =>
        labels.map((x) => {
          const row = pairs.find(
            (p) => (p.x === x && p.y === y) || (p.x === y && p.y === x),
          );
          const value = typeof row?.r === "number" ? row.r : null;
          return {
            label: fmt(value),
            value,
            detail: row || { note: "Self-correlation omitted" },
          };
        }),
      )}
    />
  );
}
export function Availability({ data }: { data: Benchmark }) {
  const cols = ["n", "events", "reported", "ci"] as const;
  const rows = data.rows.slice(0, 32);
  return (
    <Matrix
      title="Measurement availability"
      source={
        data.source.title +
        " · first " +
        rows.length +
        " endpoints · gray means unavailable"
      }
      x={["Sample size", "Events", "Reported %", "Calculated CI"]}
      y={rows.map((r) => r.label)}
      tiles={rows.map((row) =>
        cols.map((k) => ({
          label: row[k] == null ? "Missing" : "Present",
          value: row[k] == null ? null : 1,
          detail: {
            input: row,
            source: data.source.source,
            method: data.method,
          },
        })),
      )}
    />
  );
}
export function StudyDates({ studies }: { studies: Study[] }) {
  const dated = studies
    .filter((s) => typeof s.source_meta.year === "string")
    .toSorted((a, b) => Number(a.source_meta.year) - Number(b.source_meta.year))
    .slice(0, 40);
  if (!dated.length) return null;
  const years = dated
    .map((s) => Number(s.source_meta.year))
    .filter((v) => Number.isInteger(v) && v > 0 && v < 10000);
  if (years.length !== dated.length) return null;
  const min = Math.min(...years),
    max = Math.max(...years);
  const pos = (n: number) =>
    max === min ? 456 : 230 + (470 * (n - min)) / (max - min);
  return (
    <Figure
      title="Publication timeline"
      source="Publication year · Europe PMC and submitted citations · up to 40 dated records"
    >
      <div className="scroll">
        <svg
          viewBox={`0 0 750 ${dated.length * 31 + 45}`}
          style={{ minWidth: 550 }}
          width="100%"
        >
          {[...new Set(years)].map((v) => (
            <g key={v}>
              <text
                x={pos(v)}
                y={15}
                fontSize={12}
                textAnchor="middle"
                fill="currentColor"
              >
                {v}
              </text>
              <line
                x1={pos(v)}
                x2={pos(v)}
                y1={25}
                y2={dated.length * 31 + 30}
                stroke="var(--line)"
              />
            </g>
          ))}
          {dated.map((s, i) => (
            <g key={s.id} transform={`translate(0,${40 + i * 31})`}>
              <text y={4} fontSize={12} fill="currentColor">
                {s.title.slice(0, 31)}
              </text>
              <circle cx={pos(years[i])} r="6" fill="var(--accent)">
                <title>
                  {s.title} • {years[i]}
                </title>
              </circle>
            </g>
          ))}
        </svg>
      </div>
    </Figure>
  );
}

interface Front {
  cards: { id: string; [k: string]: number | string | null }[];
  excluded: string[];
  frontier: string[];
  dominated_by: Record<string, string[]>;
}
export function Frontier({
  data,
  x,
  y,
}: {
  data: Front;
  x: string;
  y: string;
}) {
  const { inspect } = useApp();
  const [zoom, magnify] = useState(1),
    [size, scale] = useState("Uniform"),
    [colour, shade] = useState("Frontier");
  const eligible = data.cards.filter((c) => !data.excluded.includes(c.id));
  const options =
    y === "largest_share"
      ? ["largest_share"]
      : [
          "completeness",
          "uncertainty_coverage",
          "source_completeness",
          "evidence_coverage",
        ];
  const norm = (n: number) => Math.min(1, Math.max(0, n));
  if (!eligible.length)
    return <Empty>No complete objective pairs for this selection.</Empty>;
  const extent = (key: string) => {
    const v = eligible.map((c) => Number(c[key]));
    return [Math.min(0, ...v), Math.max(1, ...v)];
  };
  const [a, b] = extent(x),
    [c, d] = extent(y);
  const px = (n: number) => 94 + (560 * (n - a)) / (b - a),
    py = (n: number) => 275 - (246 * (n - c)) / (d - c);
  const ticks = [0, 0.25, 0.5, 0.75, 1];
  const points = eligible
    .filter((r) => data.frontier.includes(r.id))
    .sort((l, r) => Number(l[x]) - Number(r[x]));
  return (
    <>
      <div className="fields">
        <Select
          label="Point size"
          options={["Uniform", ...options]}
          value={size}
          onChange={scale}
        />
        <Select
          label="Point color"
          options={["Frontier", ...options]}
          value={colour}
          onChange={shade}
        />
        <label>
          Zoom · {zoom}×
          <input
            aria-label="Plot zoom"
            type="range"
            min={1}
            max={3}
            step={0.5}
            value={zoom}
            onChange={(e) => magnify(+e.target.value)}
          />
        </label>
      </div>
      <Figure
        title="Reporting quality frontier"
        source={
          eligible.length +
          (y === "largest_share" ? " publication years · " : " reports · ") +
          data.excluded.length +
          " excluded · " +
          (colour === "Frontier"
            ? "purple frontier, gray dominated"
            : "darker points indicate larger " + colour)
        }
      >
        <div className="scroll" style={{ maxHeight: 600 }}>
          <svg
            width={zoom * 100 + "%"}
            viewBox="0 0 712 348"
            style={{ minWidth: 510, maxWidth: "none" }}
            role="group"
            aria-label="Pareto frontier"
          >
            {ticks.map((t) => (
              <g key={t}>
                <line
                  x1="94"
                  y1={py(c + t * (d - c))}
                  x2="654"
                  y2={py(c + t * (d - c))}
                  stroke="var(--line)"
                />
                <line
                  x1={px(a + t * (b - a))}
                  y1="29"
                  x2={px(a + t * (b - a))}
                  y2="275"
                  stroke="var(--line)"
                />
                <text
                  fontSize={11}
                  textAnchor="end"
                  x="67"
                  y={py(c + t * (d - c)) + 4}
                  fill="currentColor"
                >
                  {fmt(c + t * (d - c))}
                </text>
                <text
                  fontSize={11}
                  textAnchor="middle"
                  x={px(a + t * (b - a))}
                  y={303}
                  fill="currentColor"
                >
                  {fmt(a + t * (b - a))}
                </text>
              </g>
            ))}
            <text
              transform="translate(16,152) rotate(-90)"
              textAnchor="middle"
              fontSize={12}
              fill="currentColor"
            >
              {y}
            </text>
            <text
              x="375"
              y="333"
              textAnchor="middle"
              fontSize={12}
              fill="currentColor"
            >
              {x}
            </text>
            <polyline
              fill="none"
              stroke="var(--accent)"
              strokeDasharray="5 3"
              points={points
                .map((p) => px(Number(p[x])) + "," + py(Number(p[y])))
                .join(" ")}
            />
            {eligible.map((r) => {
              const peers = eligible.filter(
                (p) => p[x] === r[x] && p[y] === r[y],
              );
              const show = () =>
                inspect("Objective values", {
                  reports: peers,
                  dominated_by: data.dominated_by,
                });
              return (
                <g
                  key={r.id}
                  tabIndex={0}
                  role="button"
                  style={{ cursor: "pointer" }}
                  onClick={show}
                  onKeyDown={(e) => {
                    if (e.key === "Enter") {
                      e.preventDefault();
                      show();
                    }
                  }}
                  transform={`translate(${px(Number(r[x]))},${py(Number(r[y]))})`}
                >
                  <title>
                    {peers.map((p) => p.id).join(", ")} • {x} {fmt(r[x])} • {y}{" "}
                    {fmt(r[y])}
                  </title>
                  <circle
                    r={size === "Uniform" ? 9 : 6 + 9 * norm(Number(r[size]))}
                    fill={
                      colour === "Frontier" && !data.frontier.includes(r.id)
                        ? "#7b8496"
                        : "#5855db"
                    }
                    fillOpacity={
                      colour === "Frontier"
                        ? 1
                        : 0.22 + 0.78 * norm(Number(r[colour]))
                    }
                    stroke="var(--panel)"
                    strokeWidth="2"
                  />
                  {peers.length > 1 && (
                    <text textAnchor="middle" y={3} fontSize={10} fill="white">
                      {peers.length}
                    </text>
                  )}
                </g>
              );
            })}
          </svg>
        </div>
      </Figure>
    </>
  );
}
