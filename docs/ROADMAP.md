# Development roadmap

Phase 0 ends at the approval checkpoint. Phase 1 begins only after the project owner approves this plan. Estimates are in milestones because available time, hardware and source access still need confirmation.

| Phase | Deliverable and exit evidence |
| --- | --- |
| 0 · Research and specification | Eight planning documents, official-site reconnaissance, diagrams and a review of product scope, retrieval sequence, thresholds and risks. |
| 1 · Engineering foundation | Python 3.12 and locked uv environment, FastAPI health and readiness, minimal React shell, Compose PostgreSQL, configuration validation, Ruff, mypy, Pytest and GitHub Actions. Verify a clean setup on Windows and a Linux CI runner. |
| 2 · Source ingestion | Qualify the source registry. Ship a replayable CLI with bounded HTTP fetch, cleaning, fingerprints, private snapshots and run logs. Test representative pages, retries, 304s and policy skips. |
| 3 · Data and persistence | Alembic migrations and evidence-backed fact extraction. Manually verify selected fees, requirements and deadlines across all three universities. Prove duplicate prevention, failed replacement safety and history retention. |
| 4 · Keyword baseline | GIN and PostgreSQL cover-density ranking, separate BM25 experiment where appropriate, at least 30 reviewed development questions and 15 held-out questions, and a first report on development retrieval. |
| 5 · Dense retrieval | Pin embedding model revisions and pgvector storage. Compare exact dense with lexical retrieval. Report quality, memory, index size and latency. Add an ANN experiment only if the workload justifies it. |
| 6 · Hybrid and reranking | RRF over common evidence IDs, candidate/configuration sweeps and a cross-encoder comparison. Log wins and losses with reproducible configurations. |
| 7 · Grounded QA | Complete. The [closeout report](../benchmarks/phase7/REPORT.md#phase-7-closeout) covers live Ollama selection, bounded context, cited claims and abstention, incorrect claims, conflicting sources, unsupported citations, synthetic prompt instructions and model failure. |
| 8 · University intelligence | Comparisons, optional session-scoped profile and deterministic eligibility checks. Review unresolved grading scales, qualification mappings and conditional requirements. |
| 9 · Temporal intelligence | Incremental refresh and change history. Demonstrate a changed fee/deadline/module and suppress a cosmetic HTML change. Retain prior evidence and distinguish observed and effective time. |
| 10 · Frontend | Programme discovery, comparisons, questions, evidence links and permitted excerpts, profile, freshness and change history. Check mobile layout, keyboard access and loading, empty and error cases. |
| 11 · Reliability | Stage timings, redacted traces, health checks, caching only where measured, query plans and workload tests. Rehearse dependency failures and review cold and warm behaviour. |
| 12 · Deployment and user testing | Reproduce Docker setup, migrations, backup and restore, and collect consented feedback on concrete workflows. Keep personal data outside the repository. |
| 13 · Research and portfolio | Freeze configuration, score the held-out set, publish reproducible metrics, failure analysis and limitations. Deliver README, demo, report and interview material. |

## Phase 1 implementation proposal for approval

1. Add repository layout, configuration contract and pinned Python tooling. Verify clean dependency resolution and lint/type/test commands.
2. Add a FastAPI health endpoint, readiness checks and Compose PostgreSQL. Verify expected startup and a database-unavailable case.
3. Add a basic React and TypeScript shell and one project status view backed by the API. Build the production bundle and smoke-test the route.
4. Run GitHub Actions for backend checks, a real database integration check and the frontend build. Document local startup and CI results.

Each step is a coherent change with its own diff, checks, engineering log entry, Conventional Commit and verified push. Phase 1 uses local fixtures and service checks. Real site ingestion starts with the Phase 2 policy review.

## Risks and review gates

| Risk | Response |
| --- | --- |
| Official facts change while a benchmark is being built | Freeze snapshot and labels together. Publish separate freshness results against the live registry. |
| Programme pages use conflicting or incomplete publication scope | Carry the period and audience on each fact and display disagreements and unknowns. Review critical exceptions manually. |
| Access, redistribution or dynamic pages reduce source coverage | Prefer available official policy links; use approved requests and Playwright only when needed. Keep raw assets private and expose permitted evidence. |
| Local models are slow | Keep direct evidence available and benchmark small models and bounded contexts. Compare latency and memory before selecting a generator. |
| Small benchmark yields unstable comparisons | Report counts and paired outcomes, preserve held-out groups and add a fresh set for follow-up runs. |
| Personal information could enter logs or fixtures | Use synthetic cases and redact profile fields and free-text inputs by default. Review public artifacts before pushes. |

For Phase 0 review, confirm September 2027 plus historical context, the India-first qualification workflow, direct structured answers with local evidence-grounded QA, and the provisional evaluation gates. Hardware and source policy checks are work items in the phases where they become relevant. Expansion to new universities requires reviewed quality and a reliable refresh/recovery workflow.
