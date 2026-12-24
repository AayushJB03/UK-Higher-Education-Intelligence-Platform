# Architecture proposal

## System boundaries

A FastAPI modular monolith owns catalogue, ingestion, research, evaluation and temporal logic. A CLI runs ingestion and evaluation from the same package. PostgreSQL owns transactional state, structured facts and search indexes. Local inference is an optional process with a private endpoint. Ingestion is scheduled independently of request handling. The React client consumes versioned contracts.

```mermaid
flowchart LR
    UI["React / TypeScript"] --> API["FastAPI"]
    API --> Catalog["Catalogue and comparisons"]
    API --> QA["Evidence-grounded QA"]
    CLI["Ingestion and evaluation CLI"] --> Ingest["Source ingestion"]
    Ingest --> Sites["Approved university pages"]
    Ingest --> Raw["Private snapshot store"]
    Ingest --> PG[("PostgreSQL and pgvector")]
    Catalog --> PG
    QA --> PG
    QA --> Models["Local embeddings, reranker and Ollama"]
    CLI --> Eval["Evaluation runner"]
    Eval --> API
    Eval --> PG
```

| Boundary | Responsibility |
| --- | --- |
| Catalogue | Reconcile programme IDs and offerings. Query published facts, surface evidence and apply deterministic, scoped eligibility rules. |
| Ingestion | Registry, access policy, fetching, parsing and extraction. One promotion transaction updates accepted source state and related facts. |
| Retrieval | Return eligible evidence IDs and lineage via typed filters, lexical and dense ranking, fusion and optional reranking. |
| Answering | Build token-bounded context, request claims with evidence IDs, validate output and render verified facts or abstention. |
| Temporal | Compare accepted fact sets, record semantic changes and reconstruct observed history. |
| Evaluation | Replay a frozen corpus and configurations, record evidence and timings, export metrics and review examples. |

## Read path

```mermaid
flowchart TD
    Q["Question or comparison"] --> S["Resolve programme, intake and audience"]
    S --> A{"Ambiguous scope?"}
    A -->|Yes| Ask["Request clarification or show scoped choices"]
    A -->|No| F["Look up typed facts and apply evidence filters"]
    F --> D{"Structured facts sufficient?"}
    D -->|Yes| R["Render values and citations directly"]
    D -->|No| L["Keyword and optional dense retrieval"]
    L --> H["Optional fusion and reranking"]
    H --> C["Pack evidence with headings and qualifiers"]
    C --> G["Generate claims with evidence IDs"]
    G --> V["Validate IDs, scope, values and support"]
    V --> R
    V --> U["Return partial result or abstain"]
```

Scope comparisons per target offering and aggregate only after checking evidence per offering. An explicit intake filters incompatible records. A missing year in the source is a separate state. Use the same effective data version for facts, chunks and citations throughout one request. A release may run structured + lexical while new embeddings are pending. Expose which retrieval mode was available for evaluation.

Use a typed answer envelope with `status`, resolved scope, structured values, claims, evidence, source check timestamps and reasons. Suggested routes are `GET /v1/programmes`, `GET /v1/offerings/{id}`, `POST /v1/comparisons`, `POST /v1/questions`, `GET /v1/evidence/{id}` and `GET /v1/offerings/{id}/changes`. Return machine-readable validation errors and distinguish unknown data from unavailable dependencies. A structured response remains usable during a model outage. In Phase 1, implement only health/readiness and a minimal working application.

## Logical data model

```mermaid
erDiagram
    UNIVERSITY ||--o{ CAMPUS : has
    UNIVERSITY ||--o{ PROGRAMME : owns
    PROGRAMME ||--o{ OFFERING : published_as
    CAMPUS ||--o{ OFFERING : hosts
    INTAKE ||--o{ OFFERING : admits
    ACADEMIC_YEAR ||--o{ INTAKE : contains
    OFFERING ||--o{ OFFERING_MODULE : includes
    MODULE ||--o{ OFFERING_MODULE : appears_in
    UNIVERSITY ||--o{ SOURCE_DOCUMENT : publishes
    SOURCE_DOCUMENT ||--o{ SOURCE_VERSION : versions
    INGESTION_RUN ||--o{ FETCH_OBSERVATION : records
    SOURCE_DOCUMENT ||--o{ FETCH_OBSERVATION : checked_in
    SOURCE_VERSION o|--o{ FETCH_OBSERVATION : observed_as
    SOURCE_VERSION ||--o{ EVIDENCE_EXCERPT : anchors
    SOURCE_VERSION ||--o{ DOCUMENT_CHUNK : parsed_as
    DOCUMENT_CHUNK ||--o{ EMBEDDING : represents
    UNIVERSITY ||--o{ FACT_OBSERVATION : scopes
    OFFERING o|--o{ FACT_OBSERVATION : may_scope
    FACT_OBSERVATION ||--o{ FACT_EVIDENCE : supported_by
    EVIDENCE_EXCERPT ||--o{ FACT_EVIDENCE : cited_by
    FACT_OBSERVATION ||--o{ CHANGE_EVENT : newly_observed
    EVALUATION_RUN ||--o{ EVALUATION_RESULT : measures
    EVALUATION_QUESTION ||--o{ EVALUATION_RESULT : scored_in
```

| Proposed table or group | Reason and important constraints |
| --- | --- |
| University, Campus, Programme | Stable institution, location and programme identity separate from a changeable title. Campus and programme belong to a university. A campus is required for on-campus offerings. |
| AcademicYear, Intake, Offering | Academic-year codes, known start dates or documented date precision, and the combination of programme, intake, mode and location. Enforce a unique offering identity using institution IDs where available and reviewed aliases where needed. |
| Module, OfferingModule | Stable module identity, offering-specific credits and compulsory/optional status. Provenance comes from the corresponding sourced fact, so a module can change status across years. |
| FactObservation, FactEvidence | Append-only typed assertion envelope and many-to-many evidence links. Scope fields include institution, offering when applicable, intake, period, applicant groups and source/derivation metadata. Preserve review state and parser identity. Use a composite canonical identity for comparing scopes, with explicit handling for unknown dimensions. |
| Charge, EnglishRule, QualificationRule | Fact subtypes or validated typed payloads in the first release. Charge needs kind, currency, amount or explicit waiver, basis and audience. English rules model test variant, overall/section scores, validity and exception clauses. Qualification rules store country, award, subject and grade scale, with any institution tier requirement. |
| Deadline, Scholarship | Typed fact payloads for events with date precision, timezone where published, audience and round. Scholarships need award year, amount/range, fee reduction type, route and conditions. Country eligibility may require both domicile and nationality. |
| SourceDocument, SourceVersion | Stable registry identity and immutable captured representation. Keep source URL, title at capture, version identity, private artifact reference, normalised fingerprint, and source-published dates when known. |
| IngestionRun, FetchObservation | Batch metadata and per-source attempt. Track HTTP state, check time, validators, errors and a reference to a retrieved or revalidated version. |
| EvidenceExcerpt, DocumentChunk, Embedding | Precise section/table anchor, ranked retrieval unit and model-specific vector with dimension/revision. Derivations reference version and parser revision. Evidence excerpt can be a private span plus permitted public locator. |
| ChangeEvent | Accepted difference with type, old/new observations when they exist, observed time and optional publisher effective date. A removal may reference a new tombstone or closure observation. |
| EvaluationQuestion, EvaluationRun, EvaluationResult | Versioned questions and gold data references, reproducibility metadata and item-level outputs so scores can be recomputed. |

Use B-tree keys on offering identity and time-scoped fact lookups, unique source/version and derivation keys, and GIN for FTS. Keep typed fact payload validation close to the persistence boundary. Add subtype tables when query patterns require indexed, relational fields beyond the initial typed payloads. Use numeric decimals and ISO dates with precision and timezone metadata. Preserve source observations, derive resolved view rows and avoid overlapping accepted intervals for the same resolved fact scope. Conflicting observations may coexist. Use the time a fact applies and the time the system recorded or superseded it for historical queries. Migration gates cover previous data, transaction rollback and duplicate/concurrent ingestion.

## Operational decisions and trade-offs

| Decision | Alternative and reconsideration trigger |
| --- | --- |
| Modular monolith with CLI | Workers or separate services add deployment and data-coordination cost. Revisit when model jobs or ingestion demonstrably interfere with API deadlines. |
| One relational store | Dedicated search engines offer ranking features; exact scans and GIN suit the initial corpus. Adopt ANN or another store only after measured filtered latency and recall justify it. |
| Rules first for comparisons and extraction | Model-only extraction copes with unusual prose but needs more review. Try it on failed fields and promote only after evidence checks. |
| Exact local retrieval and local Ollama | Hosted models can reduce local setup but change latency, cost and data exposure. Benchmark hardware first and retain direct evidence mode on inference failure. |
| Model as a bounded text stage | The model receives selected evidence and emits typed claims. It has no tools, database access or external communications. Validate evidence IDs and scope deterministically, and check semantic support through review and targeted checks. |

Fetch only registered origins, revalidate redirects and block private-network destinations. Apply input/response bounds, sanitise displayed excerpts, use parameterised SQL, limit DB privileges and keep model endpoints private. Use structured logs for outcomes and OpenTelemetry spans for fetch, parse, database, ranking, generation and evidence validation. Avoid raw queries and profile attributes in traces. Test rollback, upstream failure, ambiguous scope, mismatched years, invalid citations and inert adversarial source fixtures. See the [data strategy](DATA_STRATEGY.md) and [evaluation protocol](EVALUATION_STRATEGY.md).

## Open design points

Confirm access and redistribution per origin, available hardware and the size of a viable local generator, which campus and mode variants are in scope, and the feasibility of institution-tier qualification mapping. Observe real user queries before expanding support for conversational follow-ups. Set a latency budget after measuring cold and warm runs on the intended hardware.
