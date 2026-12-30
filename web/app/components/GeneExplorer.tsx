"use client";
import { useState } from "react";
import { ArrowRight } from "lucide-react";
import { Box, Empty, Facts, Raw, Select, Source, fmt, useApp } from "../lib";

export function GeneExplorer() {
  const { id, genes, go, studies, inspect } = useApp(),
    [search, set] = useState(""),
    [subtype, filter] = useState("All"),
    [ix, choose] = useState(0);
  const g = genes.find((x) => x.symbol === (id || "SGCB")) ?? genes[0];
  if (!g) return <Empty>Registry unavailable.</Empty>;
  const tr = g.transcripts[ix],
    linked = studies.filter((s) => s.gene === g.symbol);
  return (
    <div className="inspector">
      <Box title="Gene directory">
        <input
          type="search"
          placeholder="Search genes"
          aria-label="Search genes"
          value={search}
          onChange={(e) => set(e.target.value)}
        />
        <Select
          label="Subtype"
          value={subtype}
          options={[...new Set(["All", ...genes.map((x) => x.subtype)])]}
          onChange={filter}
        />
        {genes
          .filter(
            (x) =>
              (subtype === "All" || x.subtype === subtype) &&
              [x.symbol, x.name, x.protein, ...x.aliases]
                .join(" ")
                .toLowerCase()
                .includes(search.toLowerCase()),
          )
          .map((x) => (
            <button
              className={"plain row line " + (g === x ? "active" : "")}
              key={x.symbol}
              onClick={() => go("Gene Explorer", x.symbol)}
            >
              {x.symbol}
              <small>{x.location}</small>
            </button>
          ))}
      </Box>
      <div className="stack">
        <Box
          title={g.symbol + " · " + g.name}
          tools={<Source href={g.reference} text="MedlinePlus" />}
        >
          <div className="actions">
            <span className="badge">{g.subtype}</span>
            <small>Reference metadata · {g.verified}</small>
          </div>
          <p>
            {g.phenotype}. {g.function}.
          </p>
          <Facts
            data={{
              protein: g.protein,
              protein_aa: g.protein_length,
              mass_Da: g.mass_da,
              locus: g.location,
              inheritance: g.inheritance,
              assembly: g.assembly,
              genomic_span_bp: g.genomic_span_bp,
              transcript_nt: tr?.length_nt,
              CDS_nt: tr?.coding_length_nt,
              translation_aa: tr?.translation_aa,
              cardiac: g.cardiac,
              respiratory: g.respiratory,
              research_status: g.research_status,
              Ensembl: g.ensembl_id,
              NCBI: g.ncbi_id,
              UniProt: g.uniprot_id,
              aliases: g.aliases.join(", "),
            }}
          />
          <small>
            Lengths are specific to the selected transcript. Protein mass refers
            to the UniProt canonical record. A dash means unavailable.
          </small>
          <Raw title="Reference record" data={g} />
        </Box>
        {tr && (
          <Box
            title="Transcript lengths · nt"
            tools={<Source href={tr.source} text="Ensembl" />}
          >
            <Select
              label="Versioned transcript"
              value={String(ix)}
              options={g.transcripts.map((x, i) => [String(i), x.accession])}
              onChange={(v) => choose(+v)}
            />
            <div className="stack">
              {g.transcripts.map((x, i) => (
                <button
                  className="plain line"
                  key={x.accession}
                  onClick={() => choose(i)}
                >
                  <small>{x.accession}</small>
                  <meter
                    max={Math.max(...g.transcripts.map((x) => x.length_nt))}
                    value={x.length_nt}
                  />
                  <span>{fmt(x.length_nt)} nt</span>
                </button>
              ))}
            </div>
            <div className="line">
              <button onClick={() => inspect(tr.accession, tr)}>
                Inspect {tr.refseq || tr.accession}
              </button>
              <button
                onClick={() =>
                  go("Measurement Auditor", "length-" + g.symbol.toLowerCase())
                }
              >
                Audit primary transcript
                <ArrowRight />
              </button>
            </div>
          </Box>
        )}
        <Box title="Associated studies">
          {linked.length ? (
            linked.map((s) => (
              <button
                className="plain row line"
                key={s.id}
                onClick={() => go("Benchmarks", s.id)}
              >
                {s.title}
                <ArrowRight />
              </button>
            ))
          ) : (
            <Empty>No linked study extract</Empty>
          )}
        </Box>
      </div>
    </div>
  );
}
