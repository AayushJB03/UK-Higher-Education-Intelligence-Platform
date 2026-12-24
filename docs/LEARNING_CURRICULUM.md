# Engineering apprenticeship

The curriculum follows project milestones. Each major feature starts with a short discussion of the problem, underlying mechanism, mathematics, complexity, alternatives, failure modes and test strategy. After shipping, trace data through the changed files and functions, run the feature independently and review what tests established, limits, follow-up improvements and interview questions. Keep learning notes under `docs/learning/`.

| Milestone | Concepts to explain | Exercise and knowledge check |
| --- | --- | --- |
| 0 · Specification | Requirements, provenance, applicability, uncertainty and baseline design. | Sketch claims from one course and one general policy. Which dates describe the facts and which describe our observations? |
| 1 · Foundation | Dependency locking, configuration, HTTP contracts, service readiness and isolated tests. | Recreate the environment and explain a failure caused by an unavailable database. What does a passing health check establish? |
| 2–3 · Ingestion and persistence | HTTP validators, DOM structure, repeatability, entity identity, transactions and migrations. | Create a synthetic page with two applicant deadlines and run the importer twice. Explain the expected rows after a failed promotion. |
| 4 · Lexical IR | Inverted indexes, tokenisation, frequency, IDF, length normalisation and cover density. | Hand-rank three short documents using BM25 and compare with PostgreSQL ranking. Why can repeated words stop helping? |
| 5–6 · Dense and hybrid IR | Vector normalisation, cosine, exact scans, ANN trade-offs, fusion and cross-attention. | Compute cosine and RRF for a small candidate set, then diagnose a filtered ANN miss. When does a reranker add cost without improving coverage? |
| 7 · Grounded QA | Token budgets, schema validation, support, abstention and untrusted inputs. | Label a three-claim answer with one misleading citation. Identify which problem a schema validator can catch. |
| 8–9 · Decision rules and time | Tri-state comparisons, grade equivalence, business rules, effective and observation time. | Model a revised 2027 fee and reconstruct the view on two dates. Where should an unknown qualification mapping appear? |
| 10–11 · Product and reliability | Accessible evidence interfaces, API errors, telemetry, caching and tail latency. | Trace a slow comparison and propose one measured fix. Show whether a change shifts P95 or only median latency. |
| 12–13 · Deployment and reporting | Recovery, onboarding, consented feedback, experimental repeatability and defence of trade-offs. | Restore from a test backup, demo a full workflow and defend one abandoned approach using measured evidence. |

## How we work together

The engineer handles routine implementation and reproducibility checks. The project owner participates where domain judgement, preference or genuine human evaluation matters. Keep exercises small enough to finish independently and record what the learner observed before reviewing the solution. Interview preparation should connect architecture to user need, state the alternative, name the failure mode and explain the evidence behind the decision. Use a measured result only after it exists.

Useful starting resources are the [research notes](RESEARCH.md), [Stanford IR textbook](https://nlp.stanford.edu/IR-book/) and [PostgreSQL text search controls](https://www.postgresql.org/docs/current/textsearch-controls.html). Start with the [Phase 0 walkthrough](learning/00-evidence-and-scope.md).
