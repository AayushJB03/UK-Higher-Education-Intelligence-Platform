# UK Higher Education Intelligence Platform

**Phase 0 proposal · 24 December 2026**

International students researching UK postgraduate study need to answer questions that span course pages, fee schedules, country guidance and scholarship policies. The platform will provide searchable, comparable facts with a link to the official passage supporting each claim. Users can see which intake and applicant group a value applies to, when it was checked and where information is incomplete.

## Initial release

Cover on-campus AI-related taught MSc offerings at Leeds, Birmingham and York, prioritising September 2027 and Indian qualifications for the first country-specific workflow. Preserve historical evidence where useful and mark its year. Begin with about 22 candidate pages across course information, modules, applications, fees, English requirements, qualification mappings and scholarships. The [source inventory](DATA_STRATEGY.md) defines the boundary.

| User task | Acceptance scenario |
| --- | --- |
| Discover programmes | Find relevant degrees by institution, title or specialism. Display campus, mode and intake so similarly named courses can be distinguished. |
| Compare shortlisted programmes | Align tuition, application fees, deposits, entry requirements, modules and deadlines. Show fee status, basis, currency and entry period alongside each value. |
| Research an application | Return course and country guidance with separate citations. Explain conditional rules, applicant deadlines, English test components and scholarship prerequisites. |
| Check published requirements | With an optional profile, evaluate supported rules criterion by criterion. Show criteria met, unmet or unresolved. Reserve admissions decisions for the institution. |
| Verify claims | Open the official source and inspect a permitted excerpt or locator, version reference and retrieval timestamp. Preserve disagreements and scope differences in the answer. |
| Track updates | Show meaningful changes with historical evidence, timestamps and old/new values when both were observed. Show stale or unavailable sources explicitly. |

## Product behaviour

A structured result carries its value, applicant scope, applicability, freshness and supporting evidence. A free-text answer may cite several passages and may answer partially. If the evidence cannot establish a 2027 tuition amount, show an unknown 2027 result and label any historical figure with its original year. A confirmed absence of an application fee requires affirmative policy evidence. A search miss yields unknown. Deadline, deposit and scholarship explanations preserve conditions and exceptions.

An optional profile should start as session-scoped input using only qualification type and country, scores, budget and preferences. Keep profiles and raw queries out of public assets and default telemetry. The first release excludes applications or payments on a student's behalf, automated admissions predictions, visa advice and coverage outside the selected universities.

## Release evidence and approval

The evaluation asks how structured, lexical, dense, hybrid and reranked retrieval affect answer accuracy, citation faithfulness and latency. Expansion depends on reviewed evidence coverage, held-out evaluation, a successful recovery drill and review of important failures. See [evaluation](EVALUATION_STRATEGY.md) and the [roadmap](ROADMAP.md).

Review the initial course and country scope, the user-facing treatment of unknown and conflicting claims, and the proposed review thresholds before approving Phase 1. Planning decisions and gaps are recorded in the [engineering log](ENGINEERING_LOG.md).
