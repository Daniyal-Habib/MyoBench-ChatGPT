"use client";
import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { ArrowRight, Save } from "lucide-react";
import {
  Box,
  ErrorBox,
  Facts,
  Level,
  Raw,
  Select,
  request,
  type Preferences,
  type Settings,
  useApp,
} from "../lib";

import { ComputeStatus } from "./ComputeStatus";
import { DeliveryAudit } from "./DeliveryAudit";
import { BackupGuide } from "./BackupGuide";

export function WorkspaceSettings() {
  const { settings, page } = useApp(),
    cache = useQueryClient();
  const [form, set] = useState<Preferences>(() => {
    const { theme, level, workers, memory_mb, precision, unit } = settings;
    return { theme, level, workers, memory_mb, precision, unit };
  });
  const save = useMutation({
    mutationFn: () => request<Settings>("settings", form),
    onSuccess: (v) => cache.setQueryData(["settings", undefined], v),
  });
  if (page === "Methodology")
    return (
      <Box title="Retrospective calculations">
        <h2>Reported and reproduced percentages</h2>
        <p>
          Each endpoint retains its numerator and denominator. Percentages equal
          100 × events / n. Match tolerance is half a unit at the source
          precision. Missing inputs stay unavailable.
        </p>
        <h2>Uncertainty</h2>
        <p>
          Wilson score and exact binomial intervals describe the fraction of
          participants with each event. Independence within an endpoint is an
          assumption. Participants may appear in multiple rows. Do not pool
          endpoints.
        </p>
        <h2>Comparison</h2>
        <p>
          Clinical context, methods and overlap are checked before distribution
          testing. Pareto analysis compares reporting dimensions only. No
          therapeutic recommendations are made.
        </p>
        <a className="link" href="/docs">
          Open API reference <ArrowRight />
        </a>
      </Box>
    );
  return (
    <>
      <Box title="Workbench defaults">
        <form
          className="stack"
          onSubmit={(e) => {
            e.preventDefault();
            save.mutate();
          }}
        >
          <div className="fields">
            <Select
              label="Theme"
              value={form.theme}
              options={["light", "dark", "system"]}
              onChange={(v) => set({ ...form, theme: v as Settings["theme"] })}
            />
            <Level
              value={form.level}
              onChange={(v) => set({ ...form, level: v })}
            />
            <label>
              Default unit
              <input
                required
                value={form.unit}
                onChange={(e) => set({ ...form, unit: e.target.value })}
              />
            </label>
            {(["precision", "workers", "memory_mb"] as const).map((k, i) => (
              <label key={k}>
                {
                  [
                    "Decimal places",
                    "Worker limit",
                    "DuckDB memory limit (MB)",
                  ][i]
                }
                <input
                  required
                  type="number"
                  min={[0, 1, 128][i]}
                  max={[10, 8, 16384][i]}
                  value={form[k]}
                  onChange={(e) => set({ ...form, [k]: +e.target.value })}
                />
              </label>
            ))}
          </div>
          <div className="actions">
            <button className="primary" disabled={save.isPending}>
              <Save />
              Save settings
            </button>
            {save.isSuccess && <span>Saved</span>}
          </div>
          <ErrorBox error={save.error} />
        </form>
      </Box>
      <ComputeStatus />
      <Box title="Local environment">
        <Facts
          data={{
            storage: settings.storage,
            version: settings.version,
            MCP: "python -m myobench.mcp_server",
          }}
        />
        <button onClick={() => cache.removeQueries({ type: "inactive" })}>
          Clear inactive query cache
        </button>
        <Raw title="Dependencies and preferences" data={settings} />
      </Box>
      <DeliveryAudit />
      <BackupGuide />
    </>
  );
}
