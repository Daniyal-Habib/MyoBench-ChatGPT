"use client";
import { useEffect, useState } from "react";
import {
  QueryClient,
  QueryClientProvider,
  useQuery,
} from "@tanstack/react-query";
import {
  Atom,
  BookMarked,
  BookOpen,
  ChartNoAxesCombined,
  ChartScatter,
  ChevronRight,
  Columns2,
  Command,
  Database,
  Dna,
  Download,
  FileText,
  FlaskConical,
  HardDrive,
  Home,
  Library,
  ListChecks,
  Moon,
  PanelLeft,
  Plus,
  Scale,
  ScanLine,
  Search,
  Settings2,
  ShieldCheck,
  Sun,
  Target,
  Upload,
} from "lucide-react";
import {
  App,
  ErrorBox,
  Modal,
  Waiting,
  request,
  type Dataset,
  type Experiment,
  type Gene,
  type Settings,
  type Study,
  useData,
} from "./lib";
import { DatasetExplorer } from "./components/DatasetExplorer";
import { DatasetImporter } from "./components/DatasetImporter";
import { StatisticalAnalysis } from "./components/StatisticalAnalysis";
import { MeasurementAuditor } from "./components/MeasurementAuditor";
import { ExperimentHistory } from "./components/ExperimentHistory";
import { GeneExplorer } from "./components/GeneExplorer";
import { WorkspaceSettings } from "./components/WorkspaceSettings";
import { StudyLibrary } from "./components/StudyLibrary";
import { Overview } from "./components/Overview";
import { BenchmarkWorkspace } from "./components/BenchmarkWorkspace";
import { ComputeIndicator } from "./components/ComputeStatus";

const groups = [
  [
    "Workspace",
    [
      ["Overview", Home, Overview],
      ["Gene Explorer", Dna, GeneExplorer],
      ["Measurement Auditor", Scale, MeasurementAuditor],
      ["Research Studies", BookOpen, StudyLibrary],
    ],
  ],
  [
    "Data",
    [
      ["Datasets", Database, DatasetExplorer],
      ["Molecular Properties", Atom, DatasetExplorer],
      ["Data Quality", ListChecks, DatasetExplorer],
    ],
  ],
  [
    "Analysis",
    [
      ["Statistical Analysis", ChartNoAxesCombined, StatisticalAnalysis],
      ["Benchmarks", Target, BenchmarkWorkspace],
      ["Comparisons", Columns2, BenchmarkWorkspace],
      ["Pareto Analysis", ChartScatter, BenchmarkWorkspace],
      ["Uncertainty", ScanLine, BenchmarkWorkspace],
      ["Experiments", FlaskConical, ExperimentHistory],
    ],
  ],
  [
    "Output",
    [
      ["Reports", FileText, ExperimentHistory],
      ["Exports", Download, ExperimentHistory],
    ],
  ],
  [
    "System",
    [
      ["Data Sources", Library, StudyLibrary],
      ["Methodology", BookMarked, WorkspaceSettings],
      ["Settings", Settings2, WorkspaceSettings],
    ],
  ],
] as const;
const pages = groups.flatMap((x) => [...x[1]]);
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
  const ActiveView = pages.find(([name]) => name === page)?.[2] ?? Overview;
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
              <ComputeIndicator />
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
            <ActiveView />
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
      {upload && <DatasetImporter close={() => setUpload(false)} />}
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
