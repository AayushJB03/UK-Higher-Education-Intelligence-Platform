# Phase 4 initial full-text retrieval results

Run `phase4-fts-development-v1` completed on 24 December 2026 using commit `123cb7cb7f8a870d993e4ed1eb72584ef8bf2fbb`. All 30 development questions ran, and the 15 held-out questions remain unscored. Of the development questions, 26 have at least one relevant passage, including two with both supported and unsupported units. The four wholly unanswerable questions are reported separately. [Machine-readable run](development-run.json) · [Benchmark guide](README.md)

## Ranking

| Metric | Top 1 | Top 3 | Top 5 |
| --- | ---: | ---: | ---: |
| Hit rate | 84.6% | 100.0% | 100.0% |
| Macro recall | 72.4% | 98.7% | 98.7% |
| Macro precision | 84.6% | 41.0% | 24.6% |
| Complete evidence | 61.5% | 96.2% | 96.2% |

MRR@5 was **0.923** and nDCG@5 was **0.934**. Complete evidence was present for **25 of 26** scored questions at both depths 3 and 5. The six comparison questions had **5 of 6** complete at depth 5. Exact-amount questions had 4 of 5 top-one hits and paraphrases had 3 of 4. The counts are too small to establish a reliable difference between those categories.

## Failure examples

| Item | Observed result |
| --- | --- |
| D10 · Leeds international deadline paraphrase | The home deadline ranked first and the international deadline ranked second. Shared programme and deadline terms outweighed the indirect audience cue. |
| D19, D20, D25 · York MSc Artificial Intelligence tuition | The first result was the distinct AI with Large Language Models fee passage. The correct plain AI programme ranked second. Broad term matching lets sibling programme names compete closely. |
| D24 · Three-university international tuition comparison | Birmingham and Leeds were present at ranks one and two. York's required AI MSc passage was missing from the top five. The question received partial recall despite a relevant first result. |
| D26–D29 · Missing application fee, deposit, wrong year and eligibility | All four queries returned passages. For example, D27 returned tuition when it asked about a deposit. A lexical match provides no evidence that the requested fact exists or applies. |

## Runtime and interpretation

The measured baseline uses PostgreSQL 17.10 under Docker with a local Windows 11 Python 3.12 runner and 20 logical CPUs. It uses unfiltered OR queries over distinct English lexemes and cover-density ranking with default normalisation. The generated vector weights headings A and bodies B. One warm-up pass was followed by five serial repeats, giving 150 timed queries. Warm latency was **1.720 ms P50** and **2.546 ms P95**. The 17-passage load took **34.567 ms**, including the transaction and index maintenance. The GIN relation occupied **24 KiB**. For the York smoke query, PostgreSQL chose the corpus primary-key index and evaluated the text match on those rows. These timings describe a small local corpus and do not establish GIN performance at scale.

These are exploratory retrieval results over derived fact passages. The labels were checked against the frozen facts and their source provenance during authoring. Independent human review is pending. Repeated programme groups, a 17-passage corpus, and treating every unjudged passage as nonrelevant limit generalisation. The run measures retrieval rather than answer correctness or abstention.

A follow-up experiment can vary explicit programme scoping while holding corpus, questions, query rewriting and ranker fixed. The development diagnostics above identify which scope mismatches it should address. Preserve the unscored split for a later frozen comparison.
