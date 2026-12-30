"use client";
import { ChevronRight } from "lucide-react";
import { Source, pct, type Benchmark, type Study, useApp } from "../lib";

export function StudyTable({
  studies,
  derived = [],
}: {
  studies: Study[];
  derived?: Benchmark[];
}) {
  const { go, inspect } = useApp();
  return (
    <div className="scroll flush">
      <table>
        <thead>
          <tr>
            {[
              "Study",
              "Gene",
              "Modality",
              "Endpoints",
              derived.length ? "Completeness" : "Method",
              "Source",
              "",
            ].map((x) => (
              <th key={x}>{x}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {studies.map((s) => {
            const n = derived.find((r) => r.id === s.id)?.summary.completeness;
            return (
              <tr key={s.id}>
                <td>
                  <button
                    className="plain bold"
                    onClick={() => inspect(s.title, s)}
                  >
                    {s.title}
                  </button>
                </td>
                <td>
                  <button
                    className="plain mono"
                    onClick={() => go("Gene Explorer", s.gene)}
                  >
                    {s.gene}
                  </button>
                </td>
                <td>
                  <span className={"badge " + s.modality}>{s.modality}</span>
                </td>
                <td>{s.rows.length}</td>
                <td>
                  {derived.length && s.kind === "clinical" ? (
                    <button
                      className="link"
                      onClick={() => go("Benchmarks", s.id)}
                    >
                      Clinical summaries
                    </button>
                  ) : derived.length ? (
                    <button
                      className="plain"
                      onClick={() =>
                        inspect(
                          s.title,
                          derived.find((r) => r.id === s.id),
                        )
                      }
                    >
                      {n != null && <meter value={n} max={1} />}
                      {pct(n)}
                    </button>
                  ) : (
                    s.method
                  )}
                </td>
                <td>
                  <Source
                    href={s.source}
                    text={String(s.source_meta?.year || "Publication")}
                  />
                </td>
                <td>
                  <button
                    className="icon"
                    aria-label={"Open " + s.title}
                    onClick={() => go("Benchmarks", s.id)}
                  >
                    <ChevronRight />
                  </button>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
