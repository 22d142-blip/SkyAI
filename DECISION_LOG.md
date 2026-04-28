# Decision Log — Monday.com BI Agent

## 1) Key Assumptions

1. monday.com data access is available via an MCP server that exposes a board item listing tool (`monday_list_board_items`).
2. Imported CSV columns are preserved in monday.com with equivalent names/semantic mapping.
3. Founder-level questions prioritize directional business insight plus confidence/caveat signaling over perfect accounting precision.
4. User questions may be vague and omit timeframe/sector; the agent should default intelligently and communicate assumptions.
5. Runtime should remain read-only against monday.com data.

## 2) Trade-offs and Rationale

### A. FastAPI + Service-Oriented Python + React/Vite split

**Choice:** FastAPI backend API + separate React/Vite frontend.

**Why:** Delivers production-grade modularity and fast iteration for data-heavy logic under time constraints. Python excels at robust parsing/normalization of messy business data.

**Trade-off:** Two deployable surfaces (frontend + backend) increase coordination complexity. Mitigated through clear env-driven API base URL and CORS configuration.

### E. MongoDB for conversational memory

**Choice:** Persist minimal interaction data (`user_query`, `agent_response`, assumptions, caveats, timestamp) in MongoDB Atlas.

**Why:** Supports leadership review trails and improves product readiness for future analytics on usage patterns and answer quality.

**Trade-off:** Requires secure secrets handling and database availability; app gracefully degrades when Mongo URL is empty.

### B. Lightweight intent parsing vs. fully LLM-orchestrated SQL/semantic planner

**Choice:** Deterministic intent parsing for core BI classes (pipeline/revenue/ops/leadership updates).

**Why:** Predictable behavior, lower latency, easier observability and testing for assignment scope.

**Trade-off:** Lower flexibility for highly nuanced natural language. Architecture keeps a clean seam to add LLM reasoning later.

### C. In-memory analytics pipeline vs. persistent warehouse

**Choice:** Fetch live board rows each request and compute metrics in-memory.

**Why:** Avoids stale data, satisfies “dynamic monday querying” requirement.

**Trade-off:** Throughput limits at large scale; future enhancement is scheduled materialization and cache invalidation policy.

### D. Resilience-first normalization vs. strict schema rejection

**Choice:** Repair what can be repaired, drop only clear bad rows, and emit caveats.

**Why:** Real founder workflows need “best possible answer now” rather than hard failures due to imperfect source data.

**Trade-off:** Some repaired values may carry residual uncertainty; explicitly surfaced in caveats.

## 3) Interpretation of “Leadership Updates”

Implemented as a concise “weekly executive brief” auto-generated on demand.  
The brief contains:

1. Open and weighted pipeline
2. Current-quarter pipeline snapshot
3. Top contributing sector
4. Ongoing execution load
5. Receivables exposure + recommended action focus

This is intentionally short, decision-oriented, and suitable for founder leadership syncs.

## 4) What I Would Do With More Time

1. Add a semantic metric layer with versioned metric definitions and audit trails.
2. Add question decomposition and follow-up question generation for ambiguous prompts.
3. Add automated board schema introspection and adaptive column mapping.
4. Introduce confidence scoring per answer component.
5. Add test suite (unit + integration with mocked MCP server) and CI pipeline.
6. Add role-aware response style (Founder, CRO, COO, Finance).
