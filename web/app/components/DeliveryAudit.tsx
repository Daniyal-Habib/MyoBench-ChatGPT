"use client";

import { RefreshCw, ShieldCheck } from "lucide-react";
import { Box, ErrorBox, Waiting, fmt, useData } from "../lib";

interface Audit {
  campaigns: number;
  candidate_records: number;
  observations: number;
  packets: number;
  pending: number;
  reviewed: number;
  legacy_reviews: number;
  integrity_failures: number;
}

interface Brief {
  summary: string;
  safe_scope_statement: string;
  provider_integration: { mcp_stdio_command: string; note: string };
}

export function DeliveryAudit() {
  const audit = useData<Audit>("delivery/audit");
  const brief = useData<Brief>("delivery/ai-brief");
  const counts = audit.data;
  return (
    <Box
      title="Workspace audit"
      tools={
        <button
          className="plain"
          onClick={() => audit.refetch()}
          disabled={audit.isFetching}
        >
          <RefreshCw className={audit.isFetching ? "spin" : ""} /> Recheck
        </button>
      }
    >
      {audit.error ? (
        <ErrorBox error={audit.error} />
      ) : counts ? (
        <>
          <dl className="facts" aria-label="All campaigns">
            {[
              ["Campaigns", counts.campaigns],
              ["Candidate records", counts.candidate_records],
              ["Observations", counts.observations],
              ["Review packets", counts.packets],
              ["Pending review", counts.pending],
              ["Verified receipts", counts.reviewed],
              ["Legacy reviews", counts.legacy_reviews],
              ["Integrity failures", counts.integrity_failures],
            ].map(([label, value]) => (
              <div key={label}>
                <dt>{label}</dt>
                <dd>{fmt(value)}</dd>
              </div>
            ))}
          </dl>
          {counts.integrity_failures > 0 ? (
            <div className="warn" role="alert">
              Packet verification failed. The affected records are blocked from
              review and export. Check a verified workspace backup.
            </div>
          ) : (
            <small>
              Checksums cover stored content. They cannot confirm reviewer
              identity or scientific validity.
            </small>
          )}
          {counts.legacy_reviews > 0 && (
            <small>
              Legacy decisions predate review checksums and remain unverified.
            </small>
          )}
        </>
      ) : (
        <Waiting />
      )}
      <div className="line">
        <h3>External AI access</h3>
        <span className="badge">
          <ShieldCheck /> Read-only audit
        </span>
      </div>
      {brief.error ? (
        <ErrorBox error={brief.error} />
      ) : brief.data ? (
        <>
          <p>{brief.data.summary}</p>
          <div className="actions">
            <code>{brief.data.provider_integration.mcp_stdio_command}</code>
            <a
              className="link"
              href="/api/v1/delivery/audit/openapi.json"
              download="audit-openapi.json"
            >
              Audit OpenAPI
            </a>
          </div>
          <details>
            <summary>Research scope and privacy</summary>
            <p>{brief.data.safe_scope_statement}</p>
            <p>{brief.data.provider_integration.note}</p>
            <small>
              Only the audit profile is restricted. Keep the full API local.
            </small>
          </details>
        </>
      ) : (
        <Waiting />
      )}
    </Box>
  );
}
