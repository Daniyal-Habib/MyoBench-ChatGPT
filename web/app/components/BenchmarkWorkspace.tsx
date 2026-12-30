"use client";
import { useState } from "react";
import { Select, useApp } from "../lib";
import { PublicCoverage } from "./PublicCoverage";
import { ParetoView } from "./ParetoView";
import { BenchmarkCompare } from "./BenchmarkCompare";

export function BenchmarkWorkspace() {
  const { page, id } = useApp();
  const [scope, setScope] = useState(
    id === "lnpdb-coverage" ? "public" : "trials",
  );
  const switchable = ["Uncertainty", "Pareto Analysis"].includes(page);
  return (
    <>
      {switchable && (
        <div className="actions">
          <Select
            label="Evidence collection"
            options={[
              ["trials", "Published studies"],
              ["public", "LNPDB · Publication coverage"],
            ]}
            value={scope}
            onChange={setScope}
          />
        </div>
      )}
      {switchable && scope === "public" ? (
        <PublicCoverage front={page === "Pareto Analysis"} />
      ) : page === "Pareto Analysis" ? (
        <ParetoView />
      ) : (
        <BenchmarkCompare />
      )}
    </>
  );
}
