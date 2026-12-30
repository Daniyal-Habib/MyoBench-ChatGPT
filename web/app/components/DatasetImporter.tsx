"use client";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { ArrowRight, Upload } from "lucide-react";
import {
  base,
  ErrorBox,
  Facts,
  Modal,
  Notes,
  Raw,
  Select,
  Table,
  Waiting,
  pct,
  request,
  type Dataset,
  type Quality,
  type Rows,
  useApp,
} from "../lib";

import { ColumnRolesEditor } from "./ColumnRolesEditor";
import {
  mappedRoles,
  type MappingPreset,
  type ColumnRoles,
} from "../datasetMapping";

interface Preview extends Pick<Rows, "columns" | "rows"> {
  token: string;
  format: string;
  encoding: string;
  types: Record<string, string>;
  quality: Quality;
}
const demoURL = base + "examples/grid-counts.csv";
const metadata = z.object({
  name: z.string().trim().min(1),
  source: z.string().trim().min(1),
  category: z.string().min(1),
  license: z.string().trim().min(1),
  version: z.string().min(1),
});
export function DatasetImporter({ close }: { close: () => void }) {
  const { datasets, go } = useApp(),
    cache = useQueryClient();
  const { register, handleSubmit, reset } = useForm<z.infer<typeof metadata>>({
    defaultValues: { version: "1.0" },
  });
  const [preset, setPreset] = useState<MappingPreset>("custom");
  const [assigned, setAssigned] = useState<ColumnRoles>({});
  const [mapping, map] = useState<Record<string, string>>({}),
    [units, unit] = useState<Record<string, string>>({}),
    [types, type] = useState<Record<string, string>>({}),
    [parent, link] = useState(""),
    [note, annotate] = useState("");
  const preview = useMutation({
    mutationFn: async (input: File | "demo") => {
      let file: File;
      if (input === "demo") {
        const response = await fetch(demoURL);
        if (!response.ok)
          throw new Error("Unable to load the bundled demo CSV");
        file = new File([await response.blob()], "grid-counts.csv", {
          type: "text/csv",
        });
      } else file = input;
      const f = new FormData();
      f.append("file", file);
      return request<Preview>("datasets/preview", f);
    },
    onSuccess: (p, input) => {
      const sample = input === "demo";
      reset({
        version: "1.0",
        name: sample
          ? "Grid counts · Software demo"
          : input.name.replace(/\.[^.]+$/, ""),
        category: "General",
        source: sample ? "MyoBench examples/grid-counts.csv" : "",
        license: sample ? "MIT" : "",
      });
      link("");
      annotate(
        sample
          ? "Integer grid points inside disks compared with rounded disk areas."
          : "",
      );
      map(Object.fromEntries(p.columns.map((k) => [k, k])));
      type(p.types);
      unit(sample ? { observed: "cells", predicted: "cells" } : {});
      setAssigned(
        sample ? { metric: "observed", group: "group", unit: "unit" } : {},
      );
      setPreset("custom");
      commit.reset();
    },
  });
  const p = preview.data;
  const demo = preview.variables === "demo";
  const commit = useMutation({
    mutationFn: async (fields: z.infer<typeof metadata>) => {
      const rename = (dict: Record<string, string>) =>
        Object.fromEntries(
          Object.entries(dict)
            .filter(([, v]) => v.trim())
            .map(([k, v]) => [mapping[k], v]),
        );
      return request<Dataset>("datasets/import", {
        ...metadata.parse(fields),
        token: p?.token,
        mapping,
        types: rename(types),
        preset,
        roles: mappedRoles(assigned, mapping),
        units: rename(units),
        parent_id: parent || null,
        metadata: note ? { context: note } : {},
      });
    },
    onSuccess: async (d) => {
      await cache.invalidateQueries({ queryKey: ["datasets"] });
      close();
      go(
        d.category === "Software demo" ? "Statistical Analysis" : "Datasets",
        d.id,
      );
    },
  });
  const busy = preview.isPending || commit.isPending;
  return (
    <Modal title="Import dataset" open onClose={close}>
      <section className="sample-panel">
        <div>
          <strong>Grid counts · Software demo</strong>
          <p>
            12 rows of geometry data. Try the column mappings and charts without
            clinical data.
          </p>
        </div>
        <div className="actions">
          <button
            type="button"
            disabled={busy}
            onClick={() => preview.mutate("demo")}
          >
            Try sample dataset
          </button>
          <a href={demoURL} download>
            Download CSV
          </a>
        </div>
      </section>
      <label
        className="drop"
        onDragOver={(e) => e.preventDefault()}
        onDrop={(e) => {
          e.preventDefault();
          if (!busy && e.dataTransfer.files[0])
            preview.mutate(e.dataTransfer.files[0]);
        }}
      >
        <Upload />
        Drop a local file or choose a file
        <small>CSV, TSV, JSON, JSONL, XLSX or Parquet · 16 MB limit</small>
        <input
          type="file"
          disabled={busy}
          accept=".csv,.tsv,.json,.jsonl,.xlsx,.parquet"
          onChange={(e) => {
            if (e.target.files?.[0]) preview.mutate(e.target.files[0]);
            e.target.value = "";
          }}
        />
      </label>
      {preview.isPending && <Waiting />}
      <ErrorBox error={preview.error} />
      {p && (
        <form
          key={p.token}
          className="stack"
          onChange={() => {
            if (commit.isError) commit.reset();
          }}
          onSubmit={handleSubmit((f) => commit.mutate(f))}
        >
          {demo && (
            <>
              <button className="primary" disabled={busy}>
                Import sample &amp; view charts <ArrowRight />
              </button>
              <small>
                Ready to import. You can also edit column names and roles below.
              </small>
              <ErrorBox error={commit.error} />
            </>
          )}
          <h2>
            Preview · {p.format} {p.encoding}
          </h2>
          <Facts
            data={{
              rows: p.quality.row_count,
              missing: p.quality.missing,
              duplicates: p.quality.duplicates,
              complete: pct(p.quality.completeness),
            }}
          />
          <Table rows={p.rows} />
          <Notes items={p.quality.warnings} />
          <Raw title="Validation details" data={p.quality} />
          <h2>Column mapping</h2>
          <div
            className="scroll mapping-table"
            tabIndex={0}
            role="region"
            aria-label="Column mapping"
          >
            <table>
              <thead>
                <tr>
                  <th>Original</th>
                  <th>Column</th>
                  <th>Type</th>
                  <th>Unit</th>
                </tr>
              </thead>
              <tbody>
                {p.columns.map((k) => (
                  <tr key={k}>
                    <td>{k}</td>
                    <td>
                      <input
                        aria-label={"Column " + k}
                        required
                        value={mapping[k]}
                        onChange={(e) =>
                          map({ ...mapping, [k]: e.target.value })
                        }
                      />
                    </td>
                    <td>
                      <select
                        aria-label={"Type " + k}
                        value={types[k]}
                        onChange={(e) =>
                          type({ ...types, [k]: e.target.value })
                        }
                      >
                        <option>number</option>
                        <option>text</option>
                      </select>
                    </td>
                    <td>
                      <input
                        aria-label={"Unit " + k}
                        value={units[k] || ""}
                        onChange={(e) =>
                          unit({ ...units, [k]: e.target.value })
                        }
                      />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <ColumnRolesEditor
            mapping={mapping}
            types={types}
            preset={preset}
            assigned={assigned}
            onChange={(next, roles) => {
              setPreset(next);
              setAssigned(roles);
            }}
          />
          {demo && (
            <p>Source · MyoBench examples/grid-counts.csv · MIT · v1.0</p>
          )}
          {!demo && (
            <>
              <h2>Source and version</h2>
              <div className="fields">
                <label>
                  Dataset name
                  <input required {...register("name")} />
                </label>
                <label>
                  Version
                  <input required {...register("version")} />
                </label>
                <label>
                  Source URL or identifier
                  <input required {...register("source")} />
                </label>
                <label>
                  License
                  <input required {...register("license")} />
                </label>
                <label>
                  Category
                  <select {...register("category")}>
                    {[
                      "General",
                      "AAV",
                      "LNP",
                      "AOC",
                      "RNA",
                      "Gene replacement",
                      "Exon skipping",
                      "Clinical trial",
                      "Natural history",
                      "Molecular properties",
                      "Measurements",
                      "Model evaluation",
                    ].map((x) => (
                      <option key={x}>{x}</option>
                    ))}
                  </select>
                </label>
                <Select
                  label="Previous version"
                  value={parent}
                  onChange={link}
                  options={[
                    ["", "New dataset"],
                    ...datasets.map(
                      (d) =>
                        [d.id, d.name + " · " + d.version] as [string, string],
                    ),
                  ]}
                />
              </div>
              <label>
                Study context
                <textarea
                  value={note}
                  placeholder="Population, endpoint, method, citation, limitations"
                  onChange={(e) => annotate(e.target.value)}
                />
              </label>
              <label className="check">
                <input type="checkbox" required />I checked reuse rights and
                removed identifying information.
              </label>
            </>
          )}
          <ErrorBox error={commit.error} />
          <button className="primary" disabled={commit.isPending}>
            Confirm import <ArrowRight />
          </button>
        </form>
      )}
    </Modal>
  );
}
