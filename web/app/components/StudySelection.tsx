"use client";
import { type Study } from "../lib";

export function StudySelection({
  studies,
  ids,
  select,
}: {
  studies: Study[];
  ids: string[];
  select: (ids: string[]) => void;
}) {
  return (
    <div className="actions">
      {studies.map((s) => (
        <label key={s.id} className="check">
          <input
            type="checkbox"
            checked={ids.includes(s.id)}
            onChange={(e) =>
              select(
                e.target.checked
                  ? [...ids, s.id]
                  : ids.filter((v) => v !== s.id),
              )
            }
          />
          {s.title}
        </label>
      ))}
    </div>
  );
}
