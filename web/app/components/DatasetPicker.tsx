"use client";
import { Select, type Dataset } from "../lib";

export function DatasetPicker({
  d,
  options,
  onChange,
}: {
  d: Dataset;
  options: Dataset[];
  onChange: (s: string) => void;
}) {
  return (
    <Select
      label="Dataset"
      value={d.id}
      options={options.map((a) => [a.id, a.name + " · v" + a.version])}
      onChange={onChange}
    />
  );
}
