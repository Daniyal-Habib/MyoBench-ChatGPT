"use client";
import { useEffect, useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import {
  Archive,
  Copy,
  Download,
  Edit3,
  Play,
  Square,
  Trash,
} from "lucide-react";
import {
  Box,
  Empty,
  ErrorBox,
  Facts,
  Raw,
  base,
  day,
  fmt,
  request,
  type Experiment,
  type Rec,
  useApp,
  useData,
} from "../lib";
import { ReportBuilder } from "./ReportBuilder";

export function ExperimentHistory() {
  const { id, experiments, go, page } = useApp(),
    cache = useQueryClient(),
    exporting = page !== "Experiments";
  const [archived, toggle] = useState(false);
  const list = experiments.filter(
    (e) =>
      (!e.archived || archived || e.id === id) &&
      (!exporting || e.status === "completed"),
  );
  const item = list.find((e) => e.id === id) || list[0];
  const path = "experiments/" + item?.id;
  const query = useData<Experiment>(path, undefined, !!item),
    e = query.data;
  const [log, append] = useState<Rec[]>([]);
  useEffect(() => {
    append([]);
    if (!item) return;
    const stream = new EventSource(base + "jobs/" + item.id + "/events");
    stream.onmessage = (event) => {
      append((prev) => [...prev, JSON.parse(event.data)]);
      cache.invalidateQueries({ queryKey: [path] });
    };
    stream.addEventListener("done", () => {
      stream.close();
      cache.invalidateQueries({ queryKey: [path] });
      cache.invalidateQueries({ queryKey: ["experiments"] });
    });
    stream.onerror = () => stream.close();
    return () => stream.close();
  }, [path, item?.id, cache]);
  const mutate = useMutation({
    mutationFn: async (action: string) => {
      if (action === "delete")
        return request<Experiment>(path, undefined, "DELETE");
      return request<Experiment>(
        path + "/" + action,
        action === "rename" ? { name: prompt("New name", e?.name) } : {},
      );
    },
    onSuccess: async (r, action) => {
      await cache.invalidateQueries({ queryKey: ["experiments"] });
      cache.invalidateQueries({ queryKey: [path] });
      go("Experiments", action === "delete" ? "" : r.id);
    },
  });
  return (
    <>
      {page === "Reports" && <ReportBuilder />}
      {page === "Exports" && (
        <Box title="Export options">
          <p>
            Choose a completed analysis below for PDF, HTML, Markdown, CSV or
            JSON. For individual tables, open the dataset and choose CSV, or
            download its quality report as CSV or JSON.
          </p>
          <div className="actions">
            <button onClick={() => go("Datasets")}>Browse datasets</button>
            <button onClick={() => go("Settings")}>Backup and restore</button>
          </div>
        </Box>
      )}
      <Box
        title={exporting ? "Completed analyses" : "Saved experiments"}
        tools={
          <label className="check">
            <input
              type="checkbox"
              checked={archived}
              onChange={(v) => toggle(v.target.checked)}
            />
            Include archived
          </label>
        }
      >
        {list.length ? (
          list.map((x) => (
            <button
              className={"plain row line " + (item.id === x.id ? "active" : "")}
              key={x.id}
              onClick={() => go(page, x.id)}
            >
              <b>{x.name}</b>
              <small>
                {x.kind} · {day(x.created)} · {fmt(x.elapsed)} s
              </small>
              <span className={"badge " + x.status}>{x.status}</span>
            </button>
          ))
        ) : (
          <Empty>
            No available experiments.{" "}
            <button className="link" onClick={() => go("Benchmarks")}>
              Save a benchmark
            </button>
          </Empty>
        )}
      </Box>
      <ErrorBox error={query.error || mutate.error} />
      {e && (
        <Box title={e.name} tools={<span className="badge">{e.project}</span>}>
          {!exporting && (
            <div className="actions">
              {["running", "queued"].includes(e.status) ? (
                <button onClick={() => mutate.mutate("cancel")}>
                  <Square />
                  Cancel
                </button>
              ) : (
                <button
                  className="primary"
                  disabled={mutate.isPending}
                  onClick={() => mutate.mutate("run")}
                >
                  <Play />
                  {e.status === "draft" ? "Run" : "Re-run"}
                </button>
              )}
              <button onClick={() => mutate.mutate("duplicate")}>
                <Copy />
                Duplicate
              </button>
              <button onClick={() => mutate.mutate("rename")}>
                <Edit3 />
                Rename
              </button>
              <button onClick={() => mutate.mutate("archive")}>
                <Archive />
                {e.archived ? "Restore" : "Archive"}
              </button>
              <button
                onClick={() => {
                  if (confirm("Permanently delete this experiment?"))
                    mutate.mutate("delete");
                }}
              >
                <Trash />
                Delete
              </button>
            </div>
          )}
          {e.status === "completed" && (
            <div className="actions">
              {["pdf", "html", "md", "csv", "json"].map((f) => (
                <a
                  key={f}
                  className="btn"
                  href={base + "reports/" + e.id + "?format=" + f}
                >
                  <Download />
                  {f.toUpperCase()}
                </a>
              ))}
            </div>
          )}
          <ErrorBox error={e.error} />
          <Facts
            data={{
              status: e.status,
              method: e.kind,
              elapsed_s: e.elapsed,
              created: day(e.created),
            }}
          />
          {e.result && <Raw title="Stored results" data={e.result} />}
          <Raw title="Job events" data={log} />
          <Raw title="Configuration and reproducibility" data={e} />
        </Box>
      )}
    </>
  );
}
