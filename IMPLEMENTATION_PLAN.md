# Delivery sequence
1. Agree on architecture, typed requests, shared actions, and ownership. See ARCHITECTURE.md and CONTRACTS.md.
2. Build analysis and ingestion, external interfaces and browser client concurrently. Integrate database migrations, job lifecycle, and source registry through the service.
3. Exercise real examples end to end and compare outputs across Python, REST, CLI and MCP.
4. Run independent QA and document actual behavior. Record scientific caveats, tests and performance.
5. Inspect rendered workspaces and reports, fix regressions, validate startup and package source.
