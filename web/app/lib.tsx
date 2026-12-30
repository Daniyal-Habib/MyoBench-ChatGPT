"use client";
import type { MappingPreset, ColumnRoles } from "./datasetMapping";
import { createContext, useContext, useState, type ReactNode } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import {
  ExternalLink,
  AlertTriangle,
  ChevronRight,
  Save,
  LoaderCircle,
  Check,
  Download,
} from "lucide-react";
import * as Dialog from "@radix-ui/react-dialog";
import { X } from "lucide-react";
export type Rec = Record<string, unknown>;
export type DataRow = Record<string, string | number | null | boolean>;
export interface Rows {
  columns: string[];
  rows: DataRow[];
  total: number;
}
export interface Gene {
  symbol: string;
  subtype: string;
  protein: string;
  phenotype: string;
  function: string;
  identifier: string;
  reference: string;
  name: string;
  aliases: string[];
  location: string;
  ensembl_id: string;
  ncbi_id: string;
  uniprot_id: string;
  protein_length: number;
  mass_da: number;
  assembly: string;
  genomic_span_bp: number;
  inheritance: string;
  research_status: string | null;
  cardiac: string | null;
  respiratory: string | null;
  verified: string;
  transcripts: {
    accession: string;
    length_nt: number;
    refseq: string | null;
    translation_aa: number | null;
    coding_length_nt: number | null;
    source: string;
  }[];
}
export interface Dataset {
  preset?: MappingPreset;
  roles?: ColumnRoles;
  id: string;
  name: string;
  category: string;
  source: string;
  version: string;
  license: string;
  units: Record<string, string>;
  row_count: number;
  classification: string;
  verification?: string;
  columns: string[];
  numeric_columns: string[];
  metadata: Rec;
  sha256: string;
  created: string;
}
export interface Study {
  kind?: "clinical";
  id: string;
  title: string;
  source: string;
  version: string;
  license: string;
  gene: string;
  modality: string;
  locator: string;
  method: string;
  cohort: string;
  time: string;
  assumptions: string[];
  rows: DataRow[];
  source_meta: Rec;
}
export interface Endpoint {
  label: string;
  n: number | null;
  events: number | null;
  reported: number | null;
  prediction: number | null;
  reproduced: number | null;
  status: string;
  reported_ci: [number, number] | null;
  reported_level: number | null;
  reported_method: string | null;
  delta: number | null;
  match: boolean | null;
  ci: [number, number] | null;
  missing: string[];
}
export interface Benchmark {
  kind?: "rates";
  id: string;
  source: Study;
  method: string;
  level: number;
  unit: string;
  rows: Endpoint[];
  summary: Record<string, number>;
  warnings: string[];
  model: { curve?: { predicted: number; observed: number }[] };
}
export interface Quality {
  preset?: MappingPreset;
  roles?: ColumnRoles;
  row_count: number;
  column_count: number;
  missing: number;
  duplicates: number;
  completeness: number;
  columns: Record<string, Rec>;
  warnings: string[];
}
export interface Experiment {
  id: string;
  name: string;
  kind: string;
  params: Rec;
  project: string;
  description: string;
  created: string;
  updated: string;
  status: string;
  elapsed: number;
  result: Rec | null;
  error: string | null;
  archived: boolean;
}
export interface ComputeInfo {
  device: "cpu" | "cuda" | "mps";
  cuda_available: boolean;
  mps_available: boolean;
  torch_available: boolean;
  fallback_reason: string | null;
}
export interface Settings extends Preferences {
  compute: ComputeInfo;
  storage: string;
  version: string;
}
export interface Preferences {
  level: number;
  theme: "light" | "dark" | "system";
  precision: number;
  unit: string;
  workers: number;
  memory_mb: number;
}
export type State = {
  studies: Study[];
  genes: Gene[];
  datasets: Dataset[];
  experiments: Experiment[];
  settings: Settings;
  go: (to: string, id?: string) => void;
  id: string;
  page: string;
  inspect: (title: string, record: unknown) => void;
  upload: () => void;
};
export const App = createContext<State | null>(null);
export const useApp = () => useContext(App)!;
export const base = "/api/v1/";
export async function request<T>(
  path: string,
  body?: unknown,
  method?: string,
): Promise<T> {
  const form = body instanceof FormData;
  const r = await fetch(base + path, {
    method: method ?? (body === undefined ? "GET" : "POST"),
    headers: form ? {} : { "Content-Type": "application/json" },
    body: form ? body : JSON.stringify(body),
  });
  const data = await r.json().catch(() => null);
  if (!r.ok) {
    const e = data?.detail ?? data?.error ?? r.statusText;
    throw new Error(typeof e === "string" ? e : JSON.stringify(e));
  }
  return data as T;
}
export function useData<T>(path: string, params?: unknown, enabled = true) {
  return useQuery({
    queryKey: [path, params],
    queryFn: () => request<T>(path, params),
    enabled,
    retry: false,
    staleTime: 30000,
  });
}
export const fmt = (x: unknown, d = 3) =>
  x == null
    ? "—"
    : typeof x === "number"
      ? x.toLocaleString("en-US", { maximumFractionDigits: d })
      : typeof x === "object"
        ? JSON.stringify(x)
        : String(x);
export const pct = (x?: number | null) =>
  x == null ? "—" : fmt(100 * x, 1) + "%";
export const day = (s: string) =>
  s
    ? new Date(s).toLocaleDateString("en-US", {
        year: "numeric",
        month: "short",
        day: "numeric",
      })
    : "—";
export function ErrorBox({ error }: { error: unknown }) {
  return error ? (
    <div role="alert" className="warn">
      <AlertTriangle size={16} />
      {error instanceof Error ? error.message : String(error)}
    </div>
  ) : null;
}
export function Waiting() {
  return (
    <div className="waiting" role="status">
      <LoaderCircle className="spin" size={16} />
      Loading local records…
    </div>
  );
}
export function Notes({ items }: { items?: string[] }) {
  return items?.length ? (
    <div className="warn">
      <AlertTriangle size={16} />
      <div>
        {items.map((s, i) => (
          <div key={i}>{s}</div>
        ))}
      </div>
    </div>
  ) : null;
}
export function Source({
  href,
  text = "Source",
}: {
  href?: string;
  text?: string;
}) {
  return href && /^https?:\/\//i.test(href) ? (
    <a className="link" href={href} target="_blank" rel="noopener noreferrer">
      {text} <ExternalLink size={13} />
    </a>
  ) : (
    <small>{href || "Source unavailable"}</small>
  );
}
export function Modal({
  title,
  open,
  onClose,
  children,
}: {
  title: string;
  open: boolean;
  onClose: () => void;
  children: ReactNode;
}) {
  return (
    <Dialog.Root
      open={open}
      onOpenChange={(v) => {
        if (!v) onClose();
      }}
    >
      <Dialog.Portal>
        <Dialog.Overlay className="overlay" />
        <Dialog.Content className="modal" aria-describedby={undefined}>
          <div className="line">
            <Dialog.Title>{title}</Dialog.Title>
            <Dialog.Close className="icon" aria-label="Close">
              <X />
            </Dialog.Close>
          </div>
          {children}
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
export function Box({
  title,
  tools,
  children,
  cls = "",
}: {
  title: string;
  tools?: ReactNode;
  children: ReactNode;
  cls?: string;
}) {
  return (
    <article className={"box " + cls}>
      <header className="line">
        <h2>{title}</h2>
        {tools}
      </header>
      {children}
    </article>
  );
}
export function Empty({ children }: { children: ReactNode }) {
  return <div className="empty">{children}</div>;
}
export function Raw({
  data,
  title = "Inspect inputs and outputs",
}: {
  data: unknown;
  title?: string;
}) {
  return (
    <details>
      <summary>
        <ChevronRight size={15} />
        {title}
      </summary>
      <pre>{JSON.stringify(data, null, 2)}</pre>
    </details>
  );
}
export function Facts({ data }: { data: Rec }) {
  const { settings } = useApp();
  return (
    <dl className="facts">
      {Object.entries(data).map(([k, v]) => (
        <div key={k}>
          <dt>{k.replaceAll("_", " ")}</dt>
          <dd>{fmt(v, settings.precision)}</dd>
        </div>
      ))}
    </dl>
  );
}
export function Table({
  rows,
  inspect,
}: {
  rows: Rec[];
  inspect?: (row: Rec) => void;
}) {
  const { settings } = useApp();
  const cols = Array.from(new Set(rows.flatMap((r) => Object.keys(r))));
  return !rows.length ? (
    <Empty>No records available</Empty>
  ) : (
    <div className="scroll">
      <table>
        <thead>
          <tr>
            {cols.map((k) => (
              <th key={k}>{k.replaceAll("_", " ")}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={i}>
              {cols.map((k) => (
                <td key={k}>
                  {inspect ? (
                    <button className="plain" onClick={() => inspect(r)}>
                      {fmt(r[k], settings.precision)}
                    </button>
                  ) : (
                    fmt(r[k], settings.precision)
                  )}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
export function Select({
  label,
  value,
  options,
  onChange,
}: {
  label: string;
  value: string;
  options: (string | [string, string])[];
  onChange: (v: string) => void;
}) {
  return (
    <label>
      {label}
      <select
        aria-label={label}
        value={value}
        onChange={(e) => onChange(e.target.value)}
      >
        {options.map((o) => {
          const [v, t] = typeof o === "string" ? [o, o] : o;
          return (
            <option value={v} key={v}>
              {t}
            </option>
          );
        })}
      </select>
    </label>
  );
}
export function Level({
  value,
  onChange,
}: {
  value: number;
  onChange: (n: number) => void;
}) {
  return (
    <label>
      Confidence (%)
      <input
        type="number"
        min="80"
        max="99.9"
        step=".1"
        required
        value={Number((value * 100).toFixed(2)) || ""}
        onChange={(e) => onChange(+e.target.value / 100)}
      />
    </label>
  );
}
export function download(filename: string, blob: Blob) {
  const a = document.createElement("a");
  a.download = filename;
  a.href = URL.createObjectURL(blob);
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}
export function SaveRun({
  kind,
  params,
  name,
}: {
  kind: string;
  params: Rec;
  name: string;
}) {
  const { go } = useApp(),
    cache = useQueryClient(),
    [open, set] = useState(false);
  const save = useMutation({
    mutationFn: async (fields: Rec) => {
      const exp = await request<Experiment>("experiments", {
        ...fields,
        kind,
        params,
      });
      await request("experiments/" + exp.id + "/run", {});
      return exp;
    },
    onSuccess: (e) => {
      cache.invalidateQueries({ queryKey: ["experiments"] });
      set(false);
      go("Experiments", e.id);
    },
  });
  return (
    <>
      <button onClick={() => set(true)}>
        <Save />
        Save experiment
      </button>
      <Modal open={open} onClose={() => set(false)} title="Save experiment">
        <form
          className="stack"
          onSubmit={(e) => {
            e.preventDefault();
            save.mutate(Object.fromEntries(new FormData(e.currentTarget)));
          }}
        >
          <label>
            Name
            <input required name="name" defaultValue={name} />
          </label>
          <label>
            Project
            <input required name="project" defaultValue="Default" />
          </label>
          <label>
            Description
            <textarea name="description" />
          </label>
          <Raw title="Configuration" data={params} />
          <ErrorBox error={save.error} />
          <button disabled={save.isPending} className="primary">
            <Check />
            Save & run
          </button>
        </form>
      </Modal>
    </>
  );
}
export function ExportJSON({ data }: { data: unknown }) {
  return (
    <button
      onClick={() =>
        download(
          "myobench.json",
          new Blob([JSON.stringify(data, null, 2)], {
            type: "application/json",
          }),
        )
      }
    >
      <Download />
      JSON
    </button>
  );
}
