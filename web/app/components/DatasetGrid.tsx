"use client";
import { useLayoutEffect, useMemo, useRef, useState } from "react";
import {
  getCoreRowModel,
  type ColumnDef,
  useReactTable,
} from "@tanstack/react-table";
import { ChevronLeft, ChevronRight, Download } from "lucide-react";
import {
  Box,
  ErrorBox,
  Waiting,
  base,
  fmt,
  type DataRow,
  type Dataset,
  type Rows,
  useApp,
  useData,
} from "../lib";

export function DatasetGrid({ d }: { d: Dataset }) {
  const { inspect, settings } = useApp();
  const [query, set] = useState(""),
    [sort, order] = useState(""),
    [desc, reverse] = useState(false),
    [offset, skip] = useState(0);
  const path = "datasets/" + d.id;
  const q = useData<Rows>(
    path +
      "/rows?" +
      new URLSearchParams({
        offset: String(offset),
        limit: "40",
        sort,
        desc: String(desc),
        search: query,
      }),
  );
  const columns = useMemo<ColumnDef<DataRow>[]>(
    () =>
      d.columns.map((id) => ({
        id,
        accessorFn: (r) => r[id],
        size: 155,
        minSize: 85,
      })),
    [d.columns],
  );
  const table = useReactTable({
    columns,
    data: q.data?.rows ?? [],
    getCoreRowModel: getCoreRowModel(),
    columnResizeMode: "onChange",
  });
  const total = q.data?.total ?? 0;
  // A row page stays bounded. For wide imports mount only the columns near
  // the viewport and reserve the omitted space with two presentation cells.
  const scroller = useRef<HTMLDivElement>(null);
  const [full, setFull] = useState(false);
  const [windowX, setWindowX] = useState({ left: 0, width: 1000 });
  const headers = table.getHeaderGroups()[0].headers;
  const virtual = headers.length > 16 && !full;
  const width = table.getTotalSize();
  useLayoutEffect(() => {
    const node = scroller.current;
    if (!node || !virtual) return;
    const measure = () => {
      setWindowX({ left: node.scrollLeft, width: node.clientWidth });
    };
    measure();
    const observer = new ResizeObserver(measure);
    observer.observe(node);
    node.addEventListener("scroll", measure, { passive: true });
    return () => {
      node.removeEventListener("scroll", measure);
      observer.disconnect();
    };
  }, [width, virtual, q.isLoading]);
  let start = 0,
    end = headers.length,
    left = 0,
    right = 0;
  if (virtual) {
    const overscan = 300;
    while (
      start < end - 1 &&
      left + headers[start].getSize() < windowX.left - overscan
    )
      left += headers[start++].getSize();
    while (
      end > start + 1 &&
      width - right - headers[end - 1].getSize() >
        windowX.left + windowX.width + overscan
    )
      right += headers[--end].getSize();
  }
  const space = (pixels: number) =>
    pixels ? (
      <td
        aria-hidden="true"
        style={{ width: pixels, padding: 0, maxWidth: "none" }}
      />
    ) : null;
  return (
    <Box
      title="Observations"
      tools={
        <div className="actions">
          <input
            type="search"
            aria-label="Filter records"
            placeholder="Filter records"
            value={query}
            onChange={(e) => {
              set(e.target.value);
              skip(0);
            }}
          />
          <a
            className="btn"
            href={
              base +
              path +
              "/export?format=csv&search=" +
              encodeURIComponent(query)
            }
          >
            <Download />
            CSV
          </a>
        </div>
      }
    >
      <details>
        <summary>Visible columns</summary>
        <div className="actions">
          {table.getAllLeafColumns().map((c) => (
            <label className="check" key={c.id}>
              <input
                type="checkbox"
                disabled={
                  c.getIsVisible() && table.getVisibleLeafColumns().length === 1
                }
                checked={c.getIsVisible()}
                onChange={c.getToggleVisibilityHandler()}
              />
              {c.id}
            </label>
          ))}
        </div>
      </details>
      <ErrorBox error={q.error} />
      {q.isLoading ? (
        <Waiting />
      ) : (
        <>
          {headers.length > 16 && (
            <label className="check">
              <input
                type="checkbox"
                checked={full}
                onChange={(e) => setFull(e.target.checked)}
              />
              Render all columns for keyboard and screen reader access
            </label>
          )}
          <div
            className="scroll"
            ref={scroller}
            tabIndex={0}
            role="region"
            aria-label="Dataset observations"
          >
            <table
              aria-colcount={headers.length}
              style={{ tableLayout: "fixed", width }}
            >
              <thead>
                <tr>
                  {space(left)}
                  {headers.slice(start, end).map((h, i) => (
                    <th
                      key={h.id}
                      scope="col"
                      aria-colindex={start + i + 1}
                      style={{ width: h.getSize() }}
                    >
                      <button
                        className="plain"
                        onClick={() => {
                          order(h.id);
                          reverse(sort === h.id && !desc);
                          skip(0);
                        }}
                      >
                        {h.id}
                        {d.units[h.id] ? " (" + d.units[h.id] + ")" : ""}
                        {sort === h.id ? (desc ? " ↓" : " ↑") : " ↕"}
                      </button>
                      <span
                        className="grip"
                        onMouseDown={h.getResizeHandler()}
                        onTouchStart={h.getResizeHandler()}
                      />
                    </th>
                  ))}
                  {space(right)}
                </tr>
              </thead>
              <tbody>
                {table.getRowModel().rows.map((r) => (
                  <tr key={r.id}>
                    {space(left)}
                    {r
                      .getVisibleCells()
                      .slice(start, end)
                      .map((c, i) => (
                        <td key={c.id} aria-colindex={start + i + 1}>
                          <button
                            className="plain"
                            onClick={() =>
                              inspect(c.column.id, {
                                row: r.original,
                                dataset: d,
                              })
                            }
                          >
                            {fmt(c.getValue(), settings.precision)}
                          </button>
                        </td>
                      ))}
                    {space(right)}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
      <div className="line">
        <small>
          {total ? offset + 1 : 0}–{Math.min(offset + 40, total)} of {total}{" "}
          records
        </small>
        <div className="actions">
          <button
            disabled={!offset}
            aria-label="Previous page"
            onClick={() => skip(offset - 40)}
          >
            <ChevronLeft />
          </button>
          <button
            disabled={offset + 40 >= total}
            aria-label="Next page"
            onClick={() => skip(offset + 40)}
          >
            <ChevronRight />
          </button>
        </div>
      </div>
    </Box>
  );
}
