"use client";
import { useState } from "react";
import { ArrowRight } from "lucide-react";
import {
  Box,
  Empty,
  ErrorBox,
  Waiting,
  Raw,
  Select,
  Source,
  type Dataset,
  type Quality,
  useApp,
  useData,
} from "../lib";
import { DataQuality } from "./DataQuality";
import { DatasetPicker } from "./DatasetPicker";
import { DatasetGrid } from "./DatasetGrid";
import { MolecularProperties } from "./MolecularProperties";

export function DatasetExplorer() {
  const { datasets, id, go, page } = useApp(),
    m = page === "Molecular Properties";
  const [filter, set] = useState(""),
    items = datasets.filter(
      (d) =>
        !m || d.category.toLowerCase().includes("molecular") || d.id === id,
    ),
    d = items.find((x) => x.id === id) ?? items[0];
  const q = useData<Quality>("datasets/" + d?.id + "/quality", undefined, !!d),
    versions = useData<Dataset[]>(
      "datasets/" + d?.id + "/versions",
      undefined,
      !!d,
    );
  if (!d) return <Empty>Import a dataset to start.</Empty>;
  const quality = q.data;
  return (
    <>
      <Box
        title={d.name}
        tools={
          <button
            className="primary"
            onClick={() =>
              go(
                d.category === "Clinical summaries"
                  ? "Benchmarks"
                  : "Statistical Analysis",
                d.id,
              )
            }
          >
            Analyze <ArrowRight />
          </button>
        }
      >
        <div className="fields">
          <DatasetPicker d={d} options={items} onChange={(s) => go(page, s)} />
          <Select
            label="Version history"
            value={d.id}
            onChange={(s) => go(page, s)}
            options={(versions.data || [d]).map((x) => [
              x.id,
              x.version + " · " + x.name,
            ])}
          />
        </div>
        <div className="actions">
          <span className="badge">{d.category}</span>
          <span>{d.classification}</span>
          {d.verification && <small>{d.verification}</small>}
          <Source href={d.source} />
          <small>
            {d.license} · {d.row_count} rows
          </small>
        </div>
        {d.id === "lnpdb-coverage" && (
          <div className="actions">
            <button onClick={() => go("Uncertainty", d.id)}>
              Leave one paper out
            </button>
            <button onClick={() => go("Pareto Analysis", d.id)}>
              Annual frontier
            </button>
          </div>
        )}
        <Raw title="Provenance and mapping" data={d} />
      </Box>
      {quality ? (
        <DataQuality
          dataset={d}
          quality={quality}
          expanded={page === "Data Quality"}
        />
      ) : q.isLoading ? (
        <Waiting />
      ) : (
        <ErrorBox error={q.error} />
      )}
      {m && <MolecularProperties d={d} />}
      <DatasetGrid key={d.id} d={d} />
      <Box
        title="Dataset directory"
        tools={
          <input
            type="search"
            aria-label="Find dataset"
            placeholder="Find dataset"
            value={filter}
            onChange={(e) => set(e.target.value)}
          />
        }
      >
        {items
          .filter((x) => x.name.toLowerCase().includes(filter.toLowerCase()))
          .map((x) => (
            <button
              className="plain row line"
              key={x.id}
              onClick={() => go(page, x.id)}
            >
              {x.name}
              <small>
                {x.category} · {x.row_count} rows
              </small>
            </button>
          ))}
      </Box>
    </>
  );
}
