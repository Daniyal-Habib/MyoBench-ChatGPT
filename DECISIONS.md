# Engineering decisions

* The revised specification supersedes the original runtime agent design. MyoBench has no provider dependencies, background AI or autonomous research actions.
* Single-origin static Next application served by FastAPI. Loopback port 8000 serves UI, API and local documentation. No separate Node server after build.
* One Python package with a typed public action dispatcher. Alembic owns experiment metadata. The dataset subsystem keeps its own schema for version indexes, storing immutable source and analytical objects separately.
* Frozen, hashed reference snapshots allow reproducible offline work. Registry expansion uses reviewed data and refreshed checksums. Missing fields remain null.
* Expensive calculations execute on bounded background threads. Cancellation prevents publication of a result, but does not interrupt an active numerical library call.
* The optional PyTorch dependency is isolated from the default environment. It profiles a non-biological software workload.
