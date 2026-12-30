"use client";
import { useState } from "react";
import { FileDown } from "lucide-react";
import { Box, Select, base, day, download, useApp } from "../lib";

export function ReportBuilder() {
  const records = useApp().experiments.filter(
    (x) => x.status === "completed" && !x.archived,
  );
  const [selected, set] = useState<string[]>([]);
  const [name, title] = useState("Research summary");
  const [format, choose] = useState("pdf");
  const [details, options] = useState({
    charts: true,
    tables: true,
    software: true,
  });
  const [busy, working] = useState(false);
  const [error, show] = useState("");
  if (!records.length) return null;
  async function save() {
    working(true);
    show("");
    try {
      const response = await fetch(base + "reports/compose", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          experiment_ids: selected,
          name,
          format,
          ...details,
        }),
      });
      if (!response.ok)
        throw new Error(
          (await response.json()).detail || "Unable to assemble report",
        );
      download("myobench-summary." + format, await response.blob());
    } catch (e) {
      show(String(e));
    } finally {
      working(false);
    }
  }
  return (
    <Box title="Report builder">
      <div className="fields">
        <label>
          Report title
          <input
            required
            maxLength={160}
            value={name}
            onChange={(e) => title(e.target.value)}
          />
        </label>
        <Select
          label="Print format"
          value={format}
          options={["pdf", "html"]}
          onChange={choose}
        />
      </div>
      <p>
        Select up to eight completed analyses. Methods, references and
        limitations stay attached.
      </p>
      <div className="stack" style={{ maxHeight: 200, overflowY: "auto" }}>
        {records.map((x) => (
          <label className="check" key={x.id}>
            <input
              type="checkbox"
              checked={selected.includes(x.id)}
              disabled={selected.length >= 8 && !selected.includes(x.id)}
              onChange={(e) =>
                set(
                  e.target.checked
                    ? [...selected, x.id]
                    : selected.filter((i) => i !== x.id),
                )
              }
            />
            {x.name} · {day(x.created)} · {x.id.slice(0, 6)}
          </label>
        ))}
      </div>
      <div className="actions" style={{ marginTop: 14 }}>
        {(["charts", "tables", "software"] as const).map((k, i) => (
          <label className="check" key={k}>
            <input
              type="checkbox"
              checked={details[k]}
              onChange={(e) => options({ ...details, [k]: e.target.checked })}
            />
            {["Rate bars", "Detail tables", "Software appendix"][i]}
          </label>
        ))}
        <button
          className="primary"
          onClick={save}
          disabled={busy || !name.trim() || !selected.length}
        >
          <FileDown />
          {busy ? "Preparing…" : "Build report"}
        </button>
      </div>
      {error && <p role="alert">{error}</p>}
    </Box>
  );
}
