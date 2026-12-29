"use client";
import { useEffect, useState } from "react";
import {
  QueryClient,
  QueryClientProvider,
  useQuery,
} from "@tanstack/react-query";
import {
  Home,
  Dna,
  Scale,
  BookOpen,
  Database,
  Atom,
  ListChecks,
  ChartNoAxesCombined,
  Target,
  Columns2,
  ScanLine,
  FlaskConical,
  FileText,
  Download,
  Library,
  BookMarked,
  Settings2,
  PanelLeft,
  Search,
  Moon,
  Sun,
  ArrowRight,
  Upload,
  Plus,
  ChevronRight,
  HardDrive,
  ShieldCheck,
  Command,
  ChartScatter,
} from "lucide-react";
import {
  App,
  Box,
  ErrorBox,
  Modal,
  Waiting,
  useData,
  request,
  Raw,
  Empty,
  useApp,
  type Study,
  type Experiment,
  type Dataset,
  type Gene,
  type Settings,
  type Benchmark,
  Source,
  pct,
  day,
} from "./lib";
import { StudyDates } from "./diagnostics";
import { Donut, Forest, palette, Figure } from "./charts";
import { Explorer, ImportFile, Stats, Audit } from "./workspace";
import { Benchmarks, Genes, Jobs, Config } from "./research";
const groups = [
  [
    "Workspace",
    [
      ["Overview", Home],
      ["Gene Explorer", Dna],
      ["Measurement Auditor", Scale],
      ["Research Studies", BookOpen],
    ],
  ],
  [
    "Data",
    [
      ["Datasets", Database],
      ["Molecular Properties", Atom],
      ["Data Quality", ListChecks],
    ],
  ],
  [
    "Analysis",
    [
      ["Statistical Analysis", ChartNoAxesCombined],
      ["Benchmarks", Target],
      ["Comparisons", Columns2],
      ["Pareto Analysis", ChartScatter],
      ["Uncertainty", ScanLine],
      ["Experiments", FlaskConical],
    ],
  ],
  [
    "Output",
    [
      ["Reports", FileText],
      ["Exports", Download],
    ],
  ],
  [
    "System",
    [
      ["Data Sources", Library],
      ["Methodology", BookMarked],
      ["Settings", Settings2],
    ],
  ],
] as const;
const pages = groups.flatMap((x) => [...x[1]]);
function Overview() {
  const { genes, datasets, experiments, studies, go, settings } = useApp();
  const [selected, set] = useState("sgcb-r4");
  const rates = studies.filter((s) => !s.kind);
  const result = useData<Benchmark>("benchmarks/reproduce", {
    report_id: selected,
    method: "wilson",
    level: settings.level,
  });
  const values = [...new Set(studies.map((s) => s.modality))].map((name) => ({
    name,
    value: studies.filter((s) => s.modality === name).length,
  }));
  const summary = useData<{ reports: Benchmark[] }>(
    "benchmarks/compare",
    { report_ids: rates.slice(0, 24).map((s) => s.id) },
    studies.length > 0,
  );
  const derived = summary.data?.reports ?? [];
  const imports = datasets.filter(
    (d) =>
      !studies.some((s) => s.id === d.id) &&
      !d.id.startsWith("length-") &&
      !["protein-properties", "lnpdb-coverage", "transcript-audit"].includes(
        d.id,
      ),
  );
  const cards = [
    ["Registered genes", genes.length, Dna, "Gene Explorer"],
    ["Datasets", datasets.length, Database, "Datasets"],
    ["Study extracts", studies.length, BookOpen, "Research Studies"],
    [
      "Completed analyses",
      experiments.filter((e) => e.status === "completed").length,
      FlaskConical,
      "Experiments",
    ],
  ] as const;
  return (
    <>
      <div className="metrics">
        {cards.map(([label, n, Icon, to], i) => (
          <button key={label} onClick={() => go(to)}>
            <span className={"tile t" + i}>
              <Icon />
            </span>
            <span>
              {label}
              <b>{n}</b>
            </span>
            <ChevronRight />
          </button>
        ))}
      </div>
      <section className="overview">
        <Box
          title="Endpoint uncertainty"
          tools={
            <select
              aria-label="Study for confidence intervals"
              value={selected}
              onChange={(e) => set(e.target.value)}
            >
              {rates.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.title}
                </option>
              ))}
            </select>
          }
        >
          {result.data ? (
            <>
              <div className="line legend">
                <span>
                  <i className="whisker" />
                  Event rate & {pct(result.data.level)} CI
                </span>
                <small>
                  {result.data.source.method} · n ={" "}
                  {result.data.summary.n_median ?? "—"} (median)
                </small>
              </div>
              <Forest data={result.data} limit={6} />
            </>
          ) : result.error ? (
            <ErrorBox error={result.error} />
          ) : (
            <Waiting />
          )}
        </Box>
        <Box
          title="Extracts by modality"
          tools={
            <button
              className="icon"
              aria-label="See research studies"
              onClick={() => go("Research Studies")}
            >
              <ArrowRight />
            </button>
          }
        >
          <Figure title="Studies by modality" source="Local study registry">
            <Donut values={values} />
            <div className="counts">
              {values.map((v, i) => (
                <button
                  key={v.name}
                  className="line plain"
                  onClick={() => go("Research Studies", v.name)}
                >
                  <span>
                    <i
                      className="dot"
                      style={{ background: palette[i % palette.length] }}
                    />
                    {v.name}
                  </span>
                  <b>{v.value}</b>
                  <small>{pct(v.value / studies.length)}</small>
                </button>
              ))}
            </div>
          </Figure>
        </Box>
      </section>
      <Box
        title="Study benchmarks"
        tools={
          <button className="link" onClick={() => go("Comparisons")}>
            Compare studies <ArrowRight />
          </button>
        }
      >
        <Studies studies={studies} derived={derived} />
      </Box>
      <Box title="Clinical outcomes and public data">
        <div className="actions">
          {studies
            .filter((s) => s.kind === "clinical")
            .map((s) => (
              <button key={s.id} onClick={() => go("Benchmarks", s.id)}>
                {s.title}
                <ChevronRight />
              </button>
            ))}
          <button onClick={() => go("Uncertainty", "lnpdb-coverage")}>
            LNPDB coverage
            <ChevronRight />
          </button>
        </div>
      </Box>
      <div className="split">
        <Box title="Recent experiments">
          {experiments.length ? (
            experiments.slice(0, 5).map((e) => (
              <button
                key={e.id}
                className="plain line row"
                onClick={() => go("Experiments", e.id)}
              >
                {e.name}
                <small>
                  {e.status} · {day(e.updated)}
                </small>
              </button>
            ))
          ) : (
            <Empty>
              No experiments yet.{" "}
              <button
                className="link"
                onClick={() => go("Statistical Analysis")}
              >
                Create analysis
              </button>
            </Empty>
          )}
        </Box>
        <Box title="Recent imports">
          {imports.length ? (
            imports.slice(0, 5).map((d) => (
              <button
                key={d.id}
                className="plain line row"
                onClick={() => go("Datasets", d.id)}
              >
                {d.name}
                <small>{day(d.created)}</small>
              </button>
            ))
          ) : (
            <Empty>
              No files imported. Reference data is ready to explore.
            </Empty>
          )}
        </Box>
      </div>
      {derived.length > 0 && (
        <p className="caption">
          {derived.reduce((a, b) => a + b.summary.matches, 0)} percentages
          reproduced at published precision ·{" "}
          {derived.reduce((a, b) => a + b.warnings.length, 0)} study warnings ·{" "}
          {new Set(studies.map((s) => s.gene)).size} genes with study extracts
        </p>
      )}
    </>
  );
}
function Studies({
  studies,
  derived = [],
}: {
  studies: Study[];
  derived?: Benchmark[];
}) {
  const { go, inspect } = useApp();
  return (
    <div className="scroll flush">
      <table>
        <thead>
          <tr>
            {[
              "Study",
              "Gene",
              "Modality",
              "Endpoints",
              derived.length ? "Completeness" : "Method",
              "Source",
              "",
            ].map((x) => (
              <th key={x}>{x}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {studies.map((s) => {
            const n = derived.find((r) => r.id === s.id)?.summary.completeness;
            return (
              <tr key={s.id}>
                <td>
                  <button
                    className="plain bold"
                    onClick={() => inspect(s.title, s)}
                  >
                    {s.title}
                  </button>
                </td>
                <td>
                  <button
                    className="plain mono"
                    onClick={() => go("Gene Explorer", s.gene)}
                  >
                    {s.gene}
                  </button>
                </td>
                <td>
                  <span className={"badge " + s.modality}>{s.modality}</span>
                </td>
                <td>{s.rows.length}</td>
                <td>
                  {derived.length && s.kind === "clinical" ? (
                    <button
                      className="link"
                      onClick={() => go("Benchmarks", s.id)}
                    >
                      Clinical summaries
                    </button>
                  ) : derived.length ? (
                    <button
                      className="plain"
                      onClick={() =>
                        inspect(
                          s.title,
                          derived.find((r) => r.id === s.id),
                        )
                      }
                    >
                      {n != null && <meter value={n} max={1} />}
                      {pct(n)}
                    </button>
                  ) : (
                    s.method
                  )}
                </td>
                <td>
                  <Source
                    href={s.source}
                    text={String(s.source_meta?.year || "Publication")}
                  />
                </td>
                <td>
                  <button
                    className="icon"
                    aria-label={"Open " + s.title}
                    onClick={() => go("Benchmarks", s.id)}
                  >
                    <ChevronRight />
                  </button>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
function LibraryPage() {
  const { studies, id, genes, page } = useApp();
  const [mode, set] = useState(id || "All");
  const [q, search] = useState("");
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
        <Studies
          studies={studies.filter(
            (s) =>
              (mode === "All" || s.modality === mode) &&
              JSON.stringify(s).toLowerCase().includes(q.toLowerCase()),
          )}
        />
      </Box>
      {page === "Research Studies" && (
        <Box title="Publication timeline">
          <StudyDates
            studies={studies.filter(
              (s) =>
                (mode === "All" || s.modality === mode) &&
                JSON.stringify(s).toLowerCase().includes(q.toLowerCase()),
            )}
          />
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
function Shell() {
  const [page, setPage] = useState("Overview"),
    [id, setId] = useState(""),
    [mini, collapse] = useState(false),
    [mobile, expand] = useState(false),
    [palette, show] = useState(false),
    [q, search] = useState(""),
    [upload, setUpload] = useState(false),
    [record, inspect] = useState<{ title: string; data: unknown } | null>(null),
    [theme, change] = useState("");
  const genes = useData<Gene[]>("genes"),
    datasets = useData<Dataset[]>("datasets"),
    studies = useData<Study[]>("studies"),
    settings = useData<Settings>("settings");
  const experiments = useQuery({
    queryKey: ["experiments"],
    queryFn: () => request<Experiment[]>("experiments"),
    refetchInterval: (q) =>
      q.state.data?.some((e) => ["queued", "running"].includes(e.status))
        ? 800
        : 15000,
    retry: false,
  });
  function go(p: string, key = "") {
    location.hash =
      encodeURIComponent(p) + (key ? "/" + encodeURIComponent(key) : "");
    setPage(p);
    setId(key);
    expand(false);
    show(false);
    search("");
    window.scrollTo(0, 0);
  }
  useEffect(() => {
    const route = () => {
      const [p, key = ""] = location.hash
        .slice(1)
        .split("/")
        .map((x) => {
          try {
            return decodeURIComponent(x);
          } catch {
            return "";
          }
        });
      setPage(pages.some((v) => v[0] === p) ? p : "Overview");
      setId(key);
    };
    route();
    window.addEventListener("hashchange", route);
    const on = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        show((v) => !v);
      }
      if (e.key === "Escape") expand(false);
    };
    window.addEventListener("keydown", on);
    return () => {
      window.removeEventListener("keydown", on);
      window.removeEventListener("hashchange", route);
    };
  }, []);
  useEffect(() => {
    if (!settings.data) return;
    const media = matchMedia("(prefers-color-scheme: dark)");
    const update = () =>
      change(
        settings.data.theme === "system"
          ? media.matches
            ? "dark"
            : "light"
          : settings.data.theme,
      );
    update();
    media.addEventListener("change", update);
    return () => media.removeEventListener("change", update);
  }, [settings.data]);
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
  }, [theme]);
  const err = [genes, datasets, studies, experiments, settings].find(
    (r) => r.error,
  );
  if (err)
    return (
      <div className="waiting">
        <ErrorBox error={err.error} />
        <button onClick={() => location.reload()}>Retry connection</button>
      </div>
    );
  if (
    !genes.data ||
    !datasets.data ||
    !studies.data ||
    !settings.data ||
    !experiments.data
  )
    return <Waiting />;
  const nav = [
    ...pages.map(([n]) => [n, n, ""]),
    ...genes.data.map((g) => [g.symbol, "Gene Explorer", g.symbol]),
    ...datasets.data.map((d) => [d.name, "Datasets", d.id]),
  ].filter((v) => v[0].toLowerCase().includes(q.toLowerCase()));
  return (
    <App.Provider
      value={{
        go,
        page,
        id,
        studies: studies.data,
        genes: genes.data,
        datasets: datasets.data,
        settings: settings.data,
        experiments: experiments.data,
        inspect: (title, data) => inspect({ title, data }),
        upload: () => setUpload(true),
      }}
    >
      <div
        className={"shell " + (mini ? "mini " : "") + (mobile ? "mobile" : "")}
      >
        {mobile && (
          <button
            aria-label="Close menu"
            className="scrim"
            onClick={() => expand(false)}
          />
        )}
        <aside>
          <button className="brand plain" onClick={() => go("Overview")}>
            <svg viewBox="0 0 32 32" aria-hidden>
              <rect width="32" height="32" rx="9" fill="#5552d9" />
              <path
                d="M6 21 11 11 M13 23 19 9 M21 21 26 11"
                stroke="white"
                strokeLinecap="round"
                strokeWidth="3.5"
              />
            </svg>
            <b>MyoBench</b>
          </button>
          <nav>
            {groups.map(([group, items]) => (
              <div key={group}>
                <h3>{group}</h3>
                {items.map(([name, Icon]) => (
                  <button
                    key={name}
                    title={name}
                    aria-label={name}
                    aria-current={page === name ? "page" : undefined}
                    onClick={() => go(name)}
                  >
                    <Icon />
                    <span>{name}</span>
                  </button>
                ))}
              </div>
            ))}
          </nav>
          <footer>
            <HardDrive />
            <span>Local workspace</span>
            <i />
          </footer>
        </aside>
        <main>
          <div className="top">
            <div className="actions">
              <button
                className="icon"
                aria-label="Toggle sidebar"
                onClick={() =>
                  innerWidth < 850 ? expand((v) => !v) : collapse((v) => !v)
                }
              >
                <PanelLeft />
              </button>
              <span className="crumb">
                {groups.find((g) => g[1].some((v) => v[0] === page))?.[0]}
                <ChevronRight />
              </span>
              {page}
            </div>
            <div className="actions">
              <button
                className="search"
                aria-label="Search workspace"
                onClick={() => show(true)}
              >
                <Search />
                <span>Search workspace</span>
                <kbd>
                  <Command /> K
                </kbd>
              </button>
              <button
                className="icon"
                aria-label="Toggle theme"
                onClick={() => change(theme === "dark" ? "light" : "dark")}
              >
                {theme === "dark" ? <Sun /> : <Moon />}
              </button>
            </div>
          </div>
          <div className="content" key={page + id}>
            <div className="line title">
              <div>
                <h1>{page === "Overview" ? "Research overview" : page}</h1>
                {page === "Overview" && (
                  <p>Muscular dystrophy research · Retrospective analysis</p>
                )}
              </div>
              <div className="actions">
                <button onClick={() => setUpload(true)}>
                  <Upload />
                  Import dataset
                </button>
                {page !== "Statistical Analysis" && (
                  <button
                    className="primary"
                    onClick={() => go("Statistical Analysis")}
                  >
                    <Plus />
                    New analysis
                  </button>
                )}
              </div>
            </div>
            {page === "Overview" ? (
              <Overview />
            ) : page === "Gene Explorer" ? (
              <Genes />
            ) : page === "Measurement Auditor" ? (
              <Audit />
            ) : ["Research Studies", "Data Sources"].includes(page) ? (
              <LibraryPage />
            ) : ["Datasets", "Molecular Properties", "Data Quality"].includes(
                page,
              ) ? (
              <Explorer />
            ) : page === "Statistical Analysis" ? (
              <Stats key={id} />
            ) : [
                "Benchmarks",
                "Comparisons",
                "Pareto Analysis",
                "Uncertainty",
              ].includes(page) ? (
              <Benchmarks key={page + id} />
            ) : ["Experiments", "Reports", "Exports"].includes(page) ? (
              <Jobs />
            ) : (
              <Config />
            )}
            <div className="foot">
              <ShieldCheck />
              Local analysis · Published and imported observations only
            </div>
          </div>
        </main>
      </div>
      <Modal
        title="Search workspace"
        open={palette}
        onClose={() => show(false)}
      >
        <input
          className="wide"
          placeholder="Find a page, dataset or gene"
          value={q}
          onChange={(e) => search(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && nav[0]) {
              e.preventDefault();
              go(nav[0][1], nav[0][2]);
            }
          }}
        />
        {nav.map(([label, to, key]) => (
          <button
            key={to + key}
            className="line row plain"
            onClick={() => go(to, key)}
          >
            {label}
            <small>{key ? to : "Page"}</small>
          </button>
        ))}
      </Modal>
      <Modal
        title={record?.title ?? "Inspect"}
        open={!!record}
        onClose={() => inspect(null)}
      >
        <pre>{JSON.stringify(record?.data, null, 2)}</pre>
      </Modal>
      {upload && <ImportFile close={() => setUpload(false)} />}
    </App.Provider>
  );
}
export default function Page() {
  const [client] = useState(() => new QueryClient());
  return (
    <QueryClientProvider client={client}>
      <Shell />
    </QueryClientProvider>
  );
}
