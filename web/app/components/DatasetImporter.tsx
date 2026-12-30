"use client";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { ArrowRight, Upload } from "lucide-react";
import {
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
  const { register, handleSubmit, setValue } = useForm<
    z.infer<typeof metadata>
  >({ defaultValues: { version: "1.0" } });
  const [preset, setPreset] = useState<MappingPreset>("custom");
  const [assigned, setAssigned] = useState<ColumnRoles>({});
  const [mapping, map] = useState<Record<string, string>>({}),
    [units, unit] = useState<Record<string, string>>({}),
    [types, type] = useState<Record<string, string>>({}),
    [parent, link] = useState(""),
    [note, annotate] = useState("");
  const preview = useMutation({
    mutationFn: async (file: File) => {
      const f = new FormData();
      f.append("file", file);
      setValue("name", file.name.replace(/\.[^.]+$/, ""));
      return request<Preview>("datasets/preview", f);
    },
    onSuccess: (p) => {
      map(Object.fromEntries(p.columns.map((k) => [k, k])));
      type(p.types);
      unit({});
      setAssigned({});
      setPreset("custom");
      commit.reset();
    },
  });
  const p = preview.data;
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
      go("Datasets", d.id);
    },
  });
  return (
    <Modal title="Import dataset" open onClose={close}>
      <label
        className="drop"
        onDragOver={(e) => e.preventDefault()}
        onDrop={(e) => {
          e.preventDefault();
          if (e.dataTransfer.files[0]) preview.mutate(e.dataTransfer.files[0]);
        }}
      >
        <Upload />
        Drop a local file or choose a file
        <small>CSV, TSV, JSON, JSONL, XLSX or Parquet · 16 MB limit</small>
        <input
          type="file"
          accept=".csv,.tsv,.json,.jsonl,.xlsx,.parquet"
          onChange={(e) => {
            if (e.target.files?.[0]) preview.mutate(e.target.files[0]);
          }}
        />
      </label>
      {preview.isPending && <Waiting />}
      <ErrorBox error={preview.error} />
      {p && (
        <form
          className="stack"
          onChange={() => {
            if (commit.isError) commit.reset();
          }}
          onSubmit={handleSubmit((f) => commit.mutate(f))}
        >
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
                  (d) => [d.id, d.name + " · " + d.version] as [string, string],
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
            <input type="checkbox" required />I checked reuse rights and removed
            identifying information.
          </label>
          <ErrorBox error={commit.error} />
          <button className="primary" disabled={commit.isPending}>
            Confirm import <ArrowRight />
          </button>
        </form>
      )}
    </Modal>
  );
}
