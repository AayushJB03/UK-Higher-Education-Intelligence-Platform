# Evaluation strategy

**Question.** How do structured retrieval, lexical retrieval, dense retrieval, hybrid retrieval and reranking affect factual accuracy, citation faithfulness and latency in UK postgraduate admissions QA?

## Dataset and labels

Build at least 30 manually validated development questions and 15 held-out questions in Phase 4. Stratify both by university, answerability and task type where possible. Include direct facts, exact values, semantic paraphrases, multi-source joins, comparisons, profile eligibility, missing data, conflicting information, older years and inert adversarial instructions in synthetic documents. Include partial questions with more than one answerable unit. Use synthetic profiles and tag synthetic stress cases for separate reporting.

Each item stores question ID, group ID, split, category, resolved scope, corpus/as-of version, expected answerable units, units requiring abstention, acceptable values and precision, acceptable evidence alternatives, relevance judgements and review status. Gold evidence points to canonical source versions and passages. Include joint evidence requirements, e.g. programme standard plus country equivalence, and define when either of multiple passages suffices. Historical examples must be judged against the frozen snapshot, not the current live page.

Group equivalent questions and paraphrases, programme families and shared source templates where practical. Keep groups in one split. Report shared-policy sources or versions that necessarily span both. The frozen source corpus is available to retrieval on both splits. Keep held-out questions, labels and prompts derived from them out of development, tuning and model extraction examples. Use development results for threshold selection. Run the held-out set after freezing the configuration and document any later reuse.

A model may suggest drafts. A person must inspect the official evidence, scope and labels for each item claimed as manually validated. The project owner reviews ambiguous or material judgements and a sample of routine annotations. If a second reviewer is available, dual-review a subset, report agreement and adjudication, and record single-review limits. Pool candidate evidence from named methods for annotation and disclose unjudged evidence.

## Experiments

Use the same corpus, split, eligible scope, evaluation compute and common passage IDs. Map structured outputs to supporting evidence IDs. Deduplicate evidence by passage ID and report retrieval metrics on answerable questions. Include a structured-only response baseline, then FTS cover density, optional BM25, exact dense, RRF, hybrid plus cross-encoder and an oracle-evidence generation run. Add a structured+retrieval arm to quantify the cascade. Keep the answer model, prompt and token budget fixed for comparable generation arms. Measure direct structured rendering as its own end-to-end arm. An oracle run helps locate failures originating in retrieval versus generation.

Tune one major variable at a time on development data. Compare chunk boundaries/overlap, embedding model, retrieval depth, RRF candidate depth and reranker depth. Record timeout and empty-result behaviour. Measure ANN only against equivalent exact scopes, with both build and query costs. Include stress cases for stale evidence, delayed ingestion, source disagreement and unsupported premises. For adversarial document tests, add harmless synthetic instructions and verify the system keeps evidence-based output and performs no actions.

## Metrics

Use macro-averaging across eligible questions for retrieval. For other ratios, report whether aggregation is micro or macro, the numerator and denominator, and n/a for empty denominators. Report per-university and question-type slices with sample counts. Let `R_k(q)` be unique returned passage IDs in top k and `G(q)` pooled relevant IDs. Missing rank positions are empty.

| Metric | Definition and purpose |
| --- | --- |
| Recall@1/3/5 | Mean of &#124;R_k ∩ G&#124; / &#124;G&#124; at k ∈ {1,3,5}, over questions with gold passage labels. Measures how much relevant evidence reaches the shortlist. Also report Hit@k as the fraction with any relevant hit. |
| Precision@k | Mean of &#124;R_k ∩ G&#124; / k on the same set. Penalises irrelevant results and missing slots. |
| MRR@k | Mean of 1/r for first relevant rank r ≤ k, otherwise 0. Shows how quickly the first useful passage appears. |
| nDCG@k | Mean of DCG/IDCG, where DCG = Σᵢ₌₁ᵏ (2^gᵢ − 1)/log₂(i+1), gᵢ is human relevance grade, and IDCG uses the ideal ranking over judgements. Omit zero-IDCG items. Rewards relevant evidence early. Use grades 0 irrelevant, 1 relevant but insufficient, 2 directly supports a required unit. |
| Complete evidence coverage@k | Mean of 1 when at least one adjudicated complete evidence set is contained in R_k, 0 otherwise. Measures recoverability for joins and comparisons. |
| Answer correctness | Required answerable units rendered correctly / required answerable units. Match canonical amount, currency, fee basis, audience, date and year as applicable. Missing required units score zero. Also report strict item accuracy requiring all units, correct abstentions and zero unsupported extras. |
| Citation precision | Valid claim-to-citation links / emitted claim-to-citation links. A link must resolve and support the linked claim in scope or contribute a required premise to a jointly sufficient evidence set. Invalid links count as errors. |
| Citation coverage | Emitted factual claims with a jointly sufficient cited evidence set / emitted factual claims. Captures whether the reader can verify each claim from the output. |
| Faithfulness | Emitted claims entailed by the supplied evidence, including scope / emitted factual claims. Direct structured responses use evidence provided by their fact records. Score scope mismatches separately. |
| Hallucination rate | Emitted factual claims judged unsupported or contradicted by the frozen in-scope authoritative corpus / emitted factual claims. Incomplete adjudication is reported separately. This tests factual grounding beyond whether the model happened to see the passage. |
| Correct abstention | Correctly withheld units with the proper reason / gold units requiring withholding. Mark missing, conflict, wrong year and scope ambiguity separately. |
| False abstention | Withheld gold-answerable units / all gold-answerable units. Track an empty response to a partly answerable question per unit. |
| Extraction accuracy | Correct expected typed slots including scope and evidence / annotated expected typed slots. Report precision = correct emitted slots / emitted slots to capture spurious extractions. |
| P50/P95 | For n observations sorted ascending, take ranks ceil(.50n) and ceil(.95n). Timings run from request start to final validated response and are split by retrieval, model and validation. Report failed/timed-out counts separately. |
| Time to first token | Time of first user-visible validated generated token minus request start. For buffered output, report time to first visible content and mark streaming TTFT n/a. |
| Tokens/query | Sum of prompt and output tokens across model calls divided by attempted questions, with prompt/output shown separately. Use the recorded model tokenizer or runtime counts. |
| Indexing time | Elapsed time from index build start to successful readiness. Measure parse, embeddings and index build separately. Report index bytes via database size measurements. |
| Memory | Peak observed RSS across named components with documented sampling cadence and idle reference. Report per-process peaks and concurrent aggregate peak separately. Track GPU memory where supported. |
| Source freshness | Age = review time minus last successful validation timestamp, including accepted 304 checks. Report median/p95 age and fraction of required sources within their configured freshness window. Missing checks count as outside window. |

Record inter-review disagreements, ambiguous policies and at least one example for each recurring failure category. Report paired changes on the same question IDs with counts and group-level bootstrap intervals where useful. With 15 held-out questions, rare-event rates are uncertain. Freeze warm-up, cache policy, number of repetitions, concurrency and hardware, and report warm and cold separately.

## Experiment record and proposed gates

Each run records experiment ID, hypothesis, Git commit, dataset and snapshot versions, dependency lock, model IDs/revisions and settings, hardware and OS, configuration, baseline, timestamps, results with counts, failure examples, interpretation, limitations and next experiment. Save schemas, configs and shareable labels in the repository, with restricted evidence stored privately.

Proposed initial release targets for discussion are complete evidence coverage@5 ≥ 80% on answerable held-out items, citation precision ≥ 95%, and zero reviewed wrong-year, unsupported eligibility or incorrect critical monetary claims in the minimum held-out suite. Report sample counts and revisit numeric targets after the development benchmark and hardware baseline. A release review also examines false abstentions, verifies source access and compares P95 latency between candidate and baseline. A failed risk gate triggers a fix and a fresh review set before expansion.
