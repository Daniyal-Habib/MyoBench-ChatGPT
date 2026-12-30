"use client";
import { useState } from "react";
import { Box, Source, useApp } from "../lib";
import { StudyDates } from "../diagnostics";
import { StudyTable } from "./StudyTable";

export function StudyLibrary() {
  const { studies, id, genes, page } = useApp();
  const [mode, set] = useState(id || "All");
  const [q, search] = useState("");
  const matches = studies.filter(
    (study) =>
      (mode === "All" || study.modality === mode) &&
      JSON.stringify(study).toLowerCase().includes(q.toLowerCase()),
  );
  return (
    <>
      <Box
        title="Published aggregate extracts"
        tools={
          <div className="actions">
            <input
              type="search"
              placeholder="Search studies"
              aria-label="Search studies"
              value={q}
              onChange={(e) => search(e.target.value)}
            />
            <select
              aria-label="Modality"
              value={mode}
              onChange={(e) => set(e.target.value)}
            >
              {[...new Set(["All", ...studies.map((s) => s.modality)])].map(
                (x) => (
                  <option key={x}>{x}</option>
                ),
              )}
            </select>
          </div>
        }
      >
        <StudyTable studies={matches} />
      </Box>
      {page === "Research Studies" && (
        <Box title="Publication timeline">
          <StudyDates studies={matches} />
        </Box>
      )}
      {page === "Data Sources" && (
        <Box title="Gene registry">
          {genes.map((g) => (
            <div key={g.symbol} className="line row">
              {g.symbol}
              <Source href={g.reference} text={g.subtype} />
            </div>
          ))}
        </Box>
      )}
    </>
  );
}
