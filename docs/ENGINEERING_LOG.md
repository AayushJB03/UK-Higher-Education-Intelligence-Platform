# Engineering log

## 24 December 2026 · Repository and product scope

- **Objective** — establish a research-only first phase for an independently designed platform.
- **Changes** — documented the audience, programme and country scope, product behaviours and approval gate.
- **Reasoning** — a three-university corpus allows review of source-specific exceptions before broadening coverage.
- **Commands and checks** — local Git status, history, and remote inspection, followed by GitHub repository metadata and remote-ref checks. Reviewed the documentation diff and checked staged whitespace before committing.
- **Results** — local Git began without commits or an origin. GitHub reported the named public repository with an empty default-branch ref and no advertised refs. The proposed first branch is `main`.
- **Failure and resolution** — default shell networking could not resolve GitHub. The authorized network check succeeded.
- **Remaining limits** — Phase 1 requires explicit approval. Official source qualification and the benchmark are addressed by later planning entries and phase gates.
- **Related commit** — `docs: define university intelligence platform scope`. Commit subjects identify the entries in Git history.


## 24 December 2026 · Research and source reconnaissance

- **Objective** — ground the proposed schema and retrieval experiments in current technical research and the official sites.
- **Changes** — documented published findings, experiments, compatibility checks, access constraints and 22 source candidates.
- **Reasoning** — source pages can mix years, applicant categories and fee types. Applicable scope must be captured at fact level.
- **Commands and checks** — inspected official pages and documentation via web search and direct fetch where available, cross-checked examples, and ran the staged diff and whitespace review.
- **Results** — Leeds, Birmingham and York showed different fee bases, publication layouts and policy scopes. An earlier Birmingham prospectus and current application page provide a useful historical-policy comparison.
- **Failure and resolution** — some direct web-tool opens and robots reads failed. Search-index evidence is labelled where needed and automated source access remains gated on live origin checks.
- **Remaining limits** — full package lock and source onboarding checks belong to later phases. No corpus or measured model results exist yet.
- **Related commit** — `docs: review retrieval research and official university sources`.


## 24 December 2026 · Architecture and evaluation

- **Objective** — define how evidence flows through the application and how candidate retrieval systems will be compared.
- **Changes** — proposed service boundaries, read path, schema and endpoint contracts, plus gold labels, splits, metric definitions and proposed gates.
- **Reasoning** — typed lookup handles exact facts, and a shared evidence representation enables paired comparison of retrieval stages. Keep a consistent provenance chain as sources are refreshed.
- **Commands and checks** — reviewed schema relationships and metric denominators against source cases and ran the staged diff and whitespace review.
- **Results** — agreed within the draft on a relational store, direct rendering path and distinct retrieval baselines. The diagrams and local documentation links receive a final validation pass before the last commit.
- **Remaining limits** — thresholds need owner review and a measured baseline. Runtime and migrations are Phase 1+ work.
- **Related commit** — `docs: design evidence architecture and evaluation protocol`.


## 24 December 2026 · Roadmap, curriculum and final checks

- **Objective** — make the approval decision and the engineering learning path concrete.
- **Changes** — defined phase exits, the four proposed Phase 1 changes, exercises, a Phase 0 knowledge check and initial robots observations.
- **Reasoning** — each phase needs visible evidence of completion, while education and evaluation should follow the same changes the project ships.
- **Commands and checks** — used curl for direct robots checks, Python for the Markdown inventory and local links, and Mermaid's parser from a temporary install for the diagrams. Reviewed staged changes and whitespace with Git before committing.
- **Results** — nine Markdown files, 22 candidate source IDs, all 14 roadmap phases and three Mermaid diagrams passed structural checks. Direct requests obtained robots responses for all five reviewed origins.
- **Failure and resolution** — direct robots requests supplied the status and available directives after the research browser could not open those URLs. The catalogue origin responded 404.
- **Remaining limits** — Phase 2 still qualifies each registered path and the terms of collection and reuse. Implementation, package pins and measured thresholds await the appropriate phases and the Phase 1 approval.
- **Related commit** — `docs: set delivery roadmap and learning milestones`.


## 24 December 2026 · Python project foundation

- **Objective** — establish a repeatable Python 3.12 development environment and validate configuration at startup.
- **Changes** — added uv metadata and lockfile, Ruff and strict mypy configuration, a Pydantic settings contract, and Pytest coverage for valid and invalid settings.
- **Reasoning** — the dependency lock records transitive versions and platform artifacts. Settings validation catches invalid inputs before a request needs the database.
- **Checks and results** — Python 3.12.14 on Windows resolved the locked environment. Ruff, formatting, mypy and all three tests passed. Reviewed the staged diff and whitespace.
- **Failure and resolution** — Ruff identified a long fixture line, and mypy rejected the settings constructor's private env-file argument. The tests now run in an isolated directory using the public constructor.
- **Related commit** — `chore: initialise locked Python development environment`.


## 24 December 2026 · API and PostgreSQL readiness

- **Objective** — distinguish a running API process from a usable database connection.
- **Changes** — added FastAPI liveness and readiness endpoints, a loopback-only Compose PostgreSQL service with pgvector available, and connection and statement timeouts for the readiness probe.
- **Reasoning** — Compose checks whether the database is accepting connections. The API checks an authenticated SQL round trip with the actual configured DSN. A short-lived psycopg connection is sufficient for this small probe. SQLAlchemy and migrations belong to the persistence phase.
- **Checks and results** — Compose configuration validated and the database container became healthy. Ruff, formatting, mypy and seven tests passed on Windows, including real PostgreSQL, available pgvector, a closed port and a simulated driver error. Reviewed the staged diff and whitespace.
- **Failure and resolution** — Docker Desktop was initially stopped. Started it and pulled the pinned image. Switched API tests to HTTPX ASGI transport after the installed Starlette TestClient emitted a deprecation warning.
- **Related commit** — `feat: add API and PostgreSQL readiness checks`.


## 24 December 2026 · React service status

- **Objective** — make local service health visible through the application's normal browser entry point.
- **Changes** — added a minimal React and TypeScript status screen, Vite's same-origin readiness proxy, a Node 24 version contract and an npm lockfile.
- **Reasoning** — the page consumes the API's public status contract and distinguishes a structured 503 from a failed request. Its request timeout and cleanup keep retries responsive.
- **Checks and results** — clean npm install, TypeScript and Vite production build passed on Windows. Headless Edge loaded the production preview with live API and PostgreSQL, then exercised loading, injected outage and network failure, successful retry and a 360px viewport. Reviewed the staged diff and whitespace.
- **Failure and resolution** — package-lock generation resolved the wrong manifest when invoked with a relative npm prefix on this host. Running npm directly in the web directory resolved it.
- **Related commit** — `feat: add React service status shell`.


## 24 December 2026 · Continuous integration and developer walkthrough

- **Objective** — verify clean installs and the Phase 1 foundation on Windows and Linux.
- **Changes** — added GitHub Actions for Windows and Linux backend checks, real PostgreSQL integration on Linux and the frontend build. Documented startup, test commands and a short practical exercise.
- **Reasoning** — the workflow uses the same lockfiles and Compose database as local development. Pinning action revisions keeps workflow dependencies reviewable.
- **Checks and results** — actionlint accepted the workflow. The final local Windows pass verified Compose configuration, the uv lock, Ruff, formatting, strict mypy and all seven tests against a running database. TypeScript and the Vite production build passed. The hosted checks publish results under the repository's CI workflow.
- **Failure and resolution** — the default shell sandbox stalled the local ASGI test run before output. The authorized local run finished in under three seconds with all tests passing.
- **Related commit** — `ci: verify Phase 1 foundation on Windows and Linux`.

## 24 December 2026 · Official source qualification

- **Objective** — verify the Phase 2 seed corpus with the actual crawler identity and record source and access decisions.
- **Changes** — added 25 source IDs, exact fetch representations, canonical hints, and main-content selectors. Included the Leeds India qualifications route, a 2027/28 Leeds catalogue entry and a Birmingham default-country control.
- **Reasoning** — canonical URLs can conflate distinct representations. The initial live collection keeps metadata and fingerprints because website access and reproduction rights are separate.
- **Checks and results** — evaluated current robots files and retrieved all 25 pages at a minimum two-second delay per origin. All produced HTML HTTP 200. Ruff, formatting, mypy, and 12 tests passed, with the existing opt-in PostgreSQL test skipped. Reviewed the staged diff.
- **Limits** — browser rendering, publisher permissions for retained live copies and fact-level scope remain separate work. York provided validators on these checks. Leeds and Birmingham did not.
- **Related commit** — `feat: qualify official university source registry`.

## 24 December 2026 · HTTP and HTML ingestion primitives

- **Objective** — retrieve reviewed pages with bounded HTTP behavior and identify meaningful changes in their main content.
- **Changes** — added a Protego-based robots check, origin pacing, capped retries, conditional request handling, media and size checks, and template-aware Beautiful Soup parsing with table locators and separate byte and content hashes.
- **Reasoning** — parsers and HTTP retries solve separate problems. Test transport with deterministic responses and a fake clock. Use visible text, section order, table structure and links for the normalized fingerprint.
- **Checks and results** — Ruff, formatting, strict mypy and 23 tests passed, with the existing opt-in PostgreSQL integration test skipped. Representative current Leeds, Birmingham and York pages and the historical Leeds catalogue parsed live in memory. Reviewed the diff.
- **Failure and resolution** — one transport smoke request received HTTP 406 for robots and failed closed. The original qualification transport settings succeeded on the representative checks. Both modes use the declared crawler identity and reject an unavailable robots policy.
- **Related commit** — `feat: fetch and parse official university pages`.

## 24 December 2026 · Ingestion CLI and replay

- **Objective** — make the reviewed corpus independently fetchable and support repeatable, private local parsing.
- **Changes** — added registry listing, scoped live fetch and authorised HTML replay. Added conditional validation, atomic latest metadata, a single-writer state lock, content-addressed replay artifacts and JSONL run journals.
- **Reasoning** — successful retrieval and successful revalidation have distinct timestamps. Only accepted parses update metadata and validators. Offline replay uses the same parser and its own artifact namespace.
- **Checks and results** — Ruff, formatting, mypy and 26 local tests passed, with the existing opt-in PostgreSQL test skipped. The live CLI fetched 25 pages, wrote 25 metadata files, and recorded a subsequent York HTTP 304. Live state contained metadata and journals only. Tests confirmed repeated replay reuses a raw blob and a failed parse preserves the previous validator. Verified local documentation links and staged whitespace.
- **Limits** — live retention is metadata-only. Fact extraction, database persistence, and user-facing change events belong to later phases.
- **Related commit** — `feat: add ingestion CLI and private HTML replay`.

## 24 December 2026 · PostgreSQL evidence schema

- **Objective** — give source identity, versions, extraction batches, evidence, facts and publication pointers explicit database constraints.
- **Changes** — added the SQLAlchemy core schema, the initial Alembic migration and isolated PostgreSQL migration verification.
- **Reasoning** — stable source IDs identify registry representations. Version and batch keys allow exact re-ingestion, composite foreign keys bind evidence and scope to the corresponding batch, and publication pointers support transactional replacement.
- **Checks and results** — all 28 tests passed with PostgreSQL, including upgrade, downgrade, re-upgrade and Alembic schema comparison. Ruff, formatting and strict mypy passed. Inspected the migration and staged whitespace.
- **Failure and resolution** — Alembic created its version table while generating the migration in the draft schema. Verified that it was the schema's only table and cleaned up that draft schema.
- **Related commit** — `feat: migrate PostgreSQL evidence schema`.

## 24 December 2026 · Scoped extraction rules

- **Objective** — produce typed facts and evidence references from seven reviewed Leeds, Birmingham and York pages.
- **Changes** — added deterministic rules for published tuition, IELTS thresholds, application deadlines and an explicit application-fee waiver. Values carry a programme, year and audience where the source establishes them.
- **Reasoning** — use publisher labels and adjacent evidence to establish scope. Leeds total fees, Birmingham annual fees and York's separate fee schedule exercise different layouts. Unsupported or ambiguous input fails the source batch.
- **Checks and results** — all 36 local tests, Ruff, formatting and mypy passed with PostgreSQL running. Inspected 17 extracted facts from the seven live pages and checked selected amounts, deadlines, qualifiers and scope against the official sections. Reviewed the staged changes.
- **Failure and resolution** — one live probe deferred Birmingham on a 406 robots response. A later check with the same crawler identity obtained the policy and verified the pages.
- **Related commit** — `feat: extract scoped facts from official evidence`.

## 24 December 2026 · Transactional import and read CLI

- **Objective** — persist extracted facts through an independently usable command and keep the current publication consistent.
- **Changes** — added atomic PostgreSQL imports, per-source locking, observation ordering, current-fact inspection and separate offline replay scope. Added startup instructions, a learning exercise and migration linting in CI.
- **Reasoning** — the version and batch keys deduplicate repeated input. One transaction binds facts and evidence and then updates the publication pointer. Older observations are retained without replacing current facts. Live evidence references keep locators and hashes while discarding document bodies.
- **Checks and results** — upgraded local PostgreSQL, verified no Alembic schema drift, imported seven official pages and read 17 facts back through the CLI with source versions and evidence. All 40 local tests passed, including duplicate, out-of-order, concurrent and rollback cases. Ruff, formatting, strict mypy and documentation link checks passed. Reviewed the staged changes.
- **Limits** — the rules cover seven registered pages and mark outputs as extracted. No ranking or cross-source verification is performed in this phase.
- **Related commit** — `feat: publish extracted facts transactionally`.

## 24 December 2026 · PostgreSQL lexical baseline

- **Objective** — rank source-backed passages with a reproducible PostgreSQL full-text search baseline.
- **Changes** — added a frozen corpus format, derived passage renderer, Alembic migration, generated weighted tsvector, GIN index and freeze/index/search commands.
- **Reasoning** — the index uses approved structured values and provenance while publisher bodies stay outside the database. OR matching over distinct English lexemes gives a permissive baseline. PostgreSQL cover-density ranks the matches with a stable passage-ID tie break.
- **Checks and results** — all 41 local tests passed with PostgreSQL, including GIN inspection, stemming, ordering, scoped filters, stop-word queries and idempotent indexing. Alembic reported no drift. A live corpus of 17 current facts was indexed and queried. The York smoke query illustrated that an unfiltered OR match can rank Birmingham tuition first.
- **Related commit** — `feat: add PostgreSQL full-text retrieval baseline`.

## 24 December 2026 · Frozen lexical benchmark and scorer

- **Objective** — define fixed evidence and question labels before measuring the baseline.
- **Changes** — froze 17 source-backed passages, authored 30 development and 15 held-out questions, and added a development-only metric runner with corpus and split validation.
- **Reasoning** — gold passage IDs pin relevance to concrete facts. Programme groups and gold passage sets are disjoint across splits. York's fee source is shared across splits through separate programme rows. Source-checking was performed during authoring and independent human review remains pending.
- **Checks and results** — all 44 local tests passed with PostgreSQL. Checks covered corpus identity, labels, split separation, metric arithmetic and refusal to score the held-out split. The frozen export preserved all eight pound-sign amounts after switching CLI output to ASCII-safe JSON.
- **Related commit** — `test: freeze Phase 4 corpus and retrieval benchmark`.

## 24 December 2026 · Initial development retrieval results

- **Objective** — measure the fixed PostgreSQL baseline and report rank quality, latency, and specific failures.
- **Changes** — recorded the development run, results, limitations, and a lexical retrieval learning exercise.
- **Reasoning** — complete evidence exposes missed slots in comparisons that hit rate hides. The report separates questions without any gold passage from the scored set.
- **Checks and results** — evaluated commit `123cb7c` in a fresh isolated PostgreSQL database. Across 26 scored development questions, recall@5 was 98.7%, complete evidence@5 was 25/26, and MRR@5 was 0.923. All four wholly unanswerable questions returned results. Recomputed aggregate metrics independently from the recorded ranks and validated corpus and dataset hashes, split exclusion and local documentation links. The held-out set remains unscored.
- **Related commit** — `docs: report initial lexical retrieval results`.

## 24 December 2026 · Exact pgvector storage and ranking

- **Objective** — add a dense counterpart to PostgreSQL lexical search over the same passage IDs.
- **Changes** — added the vector extension migration and corpus/encoder-keyed 384-dimensional embeddings with exact cosine ranking. Database tests now isolate the extension in disposable databases.
- **Reasoning** — a composite foreign key protects corpus identity and provenance. A collection is published atomically after every vector is validated. Exact scans are appropriate for 17 passages and provide the comparison point for eventual ANN experiments.
- **Checks and results** — all 49 tests passed against PostgreSQL, including migration round trips, cosine ranking, scope filtering, duplicate indexing and rejected incomplete writes. Ruff, formatting and strict mypy passed. Reviewed the staged changes.
- **Related commit** — `feat: add exact pgvector retrieval storage`.

## 24 December 2026 · Pinned CPU encoder and comparison runner

- **Objective** — produce reproducible vectors from the same fact passages and measure both retrieval methods on one protocol.
- **Changes** — added pinned BGE Small float32 ONNX inference, retrieval CLI commands, and fresh-process measurement of quality, query encoding, SQL latency, memory and storage.
- **Reasoning** — ONNX runs the chosen encoder on CPU without loading a training framework. Artifact hashes, CLS pooling, L2 normalisation and distinct query formatting identify the encoding recipe. The comparison reuses the Phase 4 scorer and excludes held-out questions.
- **Checks and results** — verified both downloaded model artifacts against the upstream revision. All 52 local tests passed with the real model and PostgreSQL. Applied the migration, observed no schema drift, and indexed and queried all 17 passages through the normal CLI. Reviewed the staged changes.
- **Related commit** — `feat: add pinned BGE encoder and retrieval comparison runner`.

## 24 December 2026 · Paired dense and lexical results

- **Objective** — measure the quality and cost of exact BGE retrieval against the existing full-text baseline.
- **Changes** — recorded both runs, a paired comparison, and a dense retrieval learning note.
- **Reasoning** — running methods in separate processes and fresh databases lets query time, process memory and storage be compared without a shared model session or stale index rows.
- **Checks and results** — the FTS rerun reproduced every Phase 4 ranked ID. On the 26 scored development questions dense improved recall@5 from 98.7% to 100% and complete evidence@5 from 25 to 26, while retrieving fewer complete sets at depth three. Dense P50/P95 was 81.608/178.989 ms and peak RSS was 283.80 MiB. Independently recomputed metrics, checked the frozen corpus and label hashes, verified the memory and storage records, and confirmed the held-out split stayed unscored.
- **Related commit** — `docs: report Phase 5 dense versus lexical retrieval`.

## 25 December 2026 · Hybrid retrieval with reciprocal rank fusion

- **Objective** — measure whether fusing full-text and exact dense ranks improves evidence coverage on the frozen development set.
- **Changes** — added `hybrid-search` and a development-only comparison arm. The fusion retains passage provenance, accepts the same scope in both candidate searches and breaks ties by passage ID. The benchmark holds the RRF constant at 60 and varies equal per-method candidate depth across 5, 10 and 17.
- **Checks and results** — before implementation, all 52 tests passed including PostgreSQL and real BGE inference, and Alembic reported no drift. Lock, lint, formatting, strict mypy and the frontend build passed. After implementation, all 54 tests passed. A scoped CLI smoke test returned two York 2027 passages with provenance. Both rerun baselines reproduced Phase 5 rankings. Independently reproduced all 90 saved fused rankings. The five development runs used 30 questions each, and the held-out set remains unscored.
- **Failure and resolution** — restored the local Compose database and rebuilt the Windows virtual environment from the lockfile using Python 3.12.14. The locked Windows ONNX Runtime still crashed on import. A Docker Desktop Linux runner with the same lockfile and the pinned model completed the full suite and the benchmark.
- **Interpretation** — all three RRF depths matched FTS quality and added query latency. Dense retained the best complete evidence count at five. Scope and reranking remain separate experiments.
- **Related commits** — `feat: fuse lexical and dense passage rankings` and `feat: benchmark RRF candidate depth on development queries`.

## 25 December 2026 · Programme and applicant-audience filtering

- **Objective** — measure programme scope and applicant audience independently and together before reranking.
- **Changes** — all three retrieval commands accept university-qualified programme targets and explicit audience codes. PostgreSQL applies filters before candidate limits. A separately committed development annotation file supplies the scopes.
- **Checks and results** — lock, lint, formatting, strict mypy, all 55 tests including PostgreSQL and BGE, and migration drift checks passed. A CLI smoke query returned the exact York MSc AI passage with source provenance. Independently reproduced 360 rankings across the 12 development arms. With combined scope, FTS, dense and RRF each achieved 26/26 complete evidence at five. Dense and RRF reached 26/26 at three, with FTS at 25/26. The held-out set remains unscored.
- **Limits** — the experiment used supplied scope and left the query, year constraints and labels unchanged. All four wholly unanswerable questions still returned passages. The comparison measured retrieval before reranking or answer validation.
- **Related commits** — `feat: filter passage retrieval by programme and audience`, `test: freeze explicit scope annotations for development questions` and `feat: compare independent development scope filters`.

## 25 December 2026 · Cross-encoder reranking

- **Objective** — measure the quality and latency of reranking the same scoped FTS and dense candidate lists.
- **Changes** — added a pinned float32 MS MARCO MiniLM-L6-v2 CPU ONNX scorer and an opt-in CLI flag. The scorer uses query and passage pairs and preserves candidate identity and provenance. The benchmark records reranking latency separately.
- **Checks and results** — all 59 tests passed including real PostgreSQL, BGE and MiniLM inference. Lock, lint, formatting, strict mypy and migration drift checks passed. A scoped reranking CLI smoke query returned the exact York passage. Both development baselines reproduced the prior scoped ranks, and independent checks reproduced 60 reranked lists.
- **Interpretation** — MiniLM moved York from fourth to third on the three-university FTS comparison, raising complete evidence at three from 25/26 to 26/26. Scoped dense already had 26/26 at three. Warm P95 rose from 1.88 to 84.71 ms for FTS and from 30.76 to 112.96 ms for dense. Held-out questions remain unscored.
- **Related commits** — `feat: add deterministic candidate reranking`, `feat: add pinned MiniLM cross-encoder inference`, `feat: expose optional cross-encoder reranking in search CLI` and `feat: measure cross-encoder quality and stage latency`.

## 30 December 2026 - Grounded QA structured baseline

- **Objective** - prevent wrong-year, wrong-programme, wrong-audience and
  unsupported citations from becoming answer claims.
- **Changes** - added explicit fact-slot and answer contracts, canonical
  evidence rendering, partial results, typed abstention reasons and
  conflict detection over the trusted frozen corpus before candidate filtering.
  Added a CLI, example request and learning note.
- **Reasoning** - structured answers provide an independent baseline against
  which a later LLM can be assessed. Null scope is not a wildcard; no
  unsupported equivalences are inferred.
- **Checks** - Ruff formatting/lint and strict mypy on the new QA and test
  files passed. All seven new tests passed. The CLI smoke test answered the
  frozen York 2027 international fee and abstained for 2028.
- **Environment** - Docker Desktop Linux engine was not running. Ollama
  failed to start because its local instance initialization was denied.
  Native Windows ONNX import crash remains a known issue.
- **Limitations** - explicit slots only; no model inference or natural-language
  resolver, no live freshness check, no general semantic conflict resolution.
  No held-out scoring was performed.
- **Regression checks** - local pytest excluding the native ONNX encoder module: 51 passed, 12 skipped (including opt-in database/model tests). Full integrated verification is still pending.

## 30 December 2026 - Bounded context and local Ollama adapter

- **Objective** - connect a bounded, validated evidence context to a local
  model while preserving the structured QA baseline on inference failure.
- **Changes** - added round-robin whole-record context packing, a loopback
  HTTP adapter with schema-constrained selection, response bounds, and
  deterministic validation of citation membership and answerable-slot coverage.
  Added the optional CLI flags and learning documentation.
- **Reasoning** - a JSON schema guarantees shape, not factual validity. The
  model can choose evidence IDs but neither change facts nor create citations.
  The byte limit is conservative and not a measured token budget. Invalid model
  responses fall back to the independent structured answer.
- **Checks** - 14 new model/context tests passed, including controlled HTTP
  responses, invalid selection, corroboration, timeout, redirect, oversized or
  incomplete response and extra generated claims. Earlier regression suite
  passed with 64 passed and 12 skipped before adding the final corroboration
  test; full repository lint, formatting and strict mypy passed. The model CLI
  against the unavailable local endpoint returned model_failure and preserved
  the partial answer (298 context bytes). A separate local tags probe timed out.
- **Limits** - real-model inference and performance are unverified. The
  model is an evidence selector only, not a general prose generator.
  No held-out scoring, no new dependencies or model downloads.
- **Final regression** - 65 passed, 12 skipped with the known crashing native
  ONNX encoder test module excluded. Ruff, formatting and mypy passed across
  all 60 Python source files; git diff --check reported no whitespace errors.

## 30 December 2026 - Natural-language fact-slot resolution

- **Objective** - accept a narrow range of natural-language questions
  without silently guessing scope, dates or fee status.
- **Changes** - added full-question grammar and reviewed aliases, typed
  resolution/clarification results, a QA orchestration boundary and
  optional CLI --question input, preserving the JSON-request path.
- **Reasoning** - a deterministic resolver is a reproducible baseline.
  Nationality alone does not establish fee classification, and month or
  academic-year ranges exceed the current evidence precision.
- **Checks** - thirty question tests passed. Five synthetic smoke examples
  were saved with reproducible outputs. The local regression suite returned
  95 passed, 12 skipped excluding the native ONNX encoder test module.
  Ruff lint, format check and strict mypy passed, including the smoke script.
- **Limits** - single fact, reviewed aliases and constrained word order only;
  no automatic conversational follow-up, multi-programme comparison,
  held-out scoring or real LLM evaluation. See the Phase 7 report.

## 1 January 2027 - Development QA evaluation

- **Objective** - separate question resolution failures, retrieval misses,
  canonical answer correctness and evidence citation validity.
- **Changes** - added exact canonical fact scorer and development-only
  evaluation runner, replay of eight saved rankers at two depths, per-item
  and grouped results, five independent synthetic abstention cases,
  reproducible hash-linked output and eight evaluator tests.
- **Results** - natural original questions: 30 unsupported, 0/33 supported
  units answered. Gold-scope all-evidence diagnostic: 33/33; scoped dense
  and scoped RRF at depth 3 also recover 33/33. All emitted diagnostic
  citations valid. Five correct-reason synthetic abstentions.
- **Checks** - 103 regression tests passed, 12 skipped, native Windows
  ONNX module excluded; lint and strict mypy passed, smoke artifact saved.
- **Limits** - gold scope is derived from gold IDs. Undefined citation
  metrics when no claims emitted. No held-out score or live inference
  results. Parser coverage is the next priority.

## 2 January 2027 - Expanded natural-language question coverage

- **Changes** — extended the resolver with additional tuition, billing basis,
  deadline and policy question forms. Tuition comparisons request separate
  evidence slots for each programme or fee rate and retain the existing
  evidence checks for each slot.
- **Results** — 11/33 correct supported units and 9/26 complete supported
  question sets, with 11/11 valid citation links. The new development artifact
  records per-question results. The held-out set remains unscored.
- **Checks** — 121 tests passed and 13 skipped on Linux. The new cases cover
  multi-programme evidence, applicant scope, repeated or unknown programmes,
  ambiguous dates, and unrecognized instructions.

## 2 January 2027 - Published IELTS requirements

- **Changes** — added overall and component score queries, IELTS comparisons,
  and a response that flags the waiver clause while citing published scores.
- **Scope** — yearless questions use a unique applicant-unspecified published
  scope per programme. Ambiguous years require clarification, and the normal
  evidence gate still handles conflicting or unretrieved evidence.
- **Results** — 18/33 supported units and 15/26 complete supported question
  sets with 18/18 valid citation links on the frozen development benchmark.
  Four wholly unanswerable questions emitted zero claims. The held-out set
  remains unscored.

## 2 January 2027 - Phase 7 closeout

- **Changes** — restricted the Ollama response schema to the packed evidence
  IDs and rejected unsolicited tool calls. Added replay of unfiltered rankings
  through the natural-language answer path and verification of wrong claims,
  unsupported citations, synthetic instructions and model failure.
- **Results** — the live Ollama CPU run preserved the deterministic answer in
  all four cases. In development replay, all three rankers retained 18/33
  supported units at five candidates. Dense retained 17/33 at three.
- **Checks** — 135 local tests passed and 13 optional tests were skipped. The
  saved gold-scope and abstention results reproduced. Phase 13 retains the
  held-out questions and release evaluation.
