# Phase 7 - Grounded answers from scoped evidence

## Why retrieval is insufficient

Retrieval identifies potentially relevant evidence. It does not establish
whether an amount applies to the requested intake, programme, applicant group,
or fact type. A highly ranked 2027 fee cannot answer a 2028 fee request.
A valid citation ID does not prove the citation supports a claim.

The baseline accepts an explicit fact slot (university, programme or policy,
entry year, audience and fact kind). It matches the slot to the trusted frozen
corpus, checks contradictions before candidate filtering, and emits canonical
passage text with its evidence ID and provenance. No model invents a value or
citation. Partial answers are allowed; unanswered slots include stable reasons.

Null scope means a source did not establish that dimension. It is not a wildcard.
Exact matching is conservative: even the closely related international and
international-including-EU audience codes are not merged yet. We prefer a
false abstention to an unsupported equivalence until the policy is reviewed.

## Data flow

```mermaid
flowchart LR
    R[Explicit fact slots] --> G[Scope gate]
    C[Trusted frozen corpus] --> G
    G --> X[Check conflicting facts]
    X --> F[Optional ranked candidate filter]
    F --> A[Canonical claim or abstention]
    C --> A
```

The current scan takes O(S * N) time for S slots and N passages, plus corpus
serialization/hash and output construction; auxiliary memory is O(N) for
identity and ID lookups, excluding output. The request is bounded to ten slots.
A future indexed structured query can avoid rescanning the entire corpus.
A model-only approach is more flexible but cannot deterministically guarantee
scope or numerical accuracy. The eventual model will operate behind a validated
contract, not provide the source of truth.

Identical heading/body values are treated as corroboration. Different rendered
values for exactly the same scope are treated conservatively as conflicts;
semantic equivalence across alternative phrasing is not yet recognized. The
trusted-corpus assumption remains essential: passage IDs cannot by themselves
validate the accuracy or integrity of arbitrary external text. A future live
implementation must use a consistent versioned snapshot and verify extraction.

## Run and learn

From the repository root:

```sh
uv run --locked python -m university_intelligence.qa benchmarks/phase4/corpus.json benchmarks/phase7/example-request.json
uv run --locked pytest tests/test_grounded_qa.py
```

Modify the example to request an unsupported audience or programme. Explain
the difference between missing_fact, wrong_year, audience_mismatch and
not_retrieved. Then add a test for two independent sources agreeing on a fee.

Interview questions:

- Why is a relevant retrieved passage not enough to support an answer?
- Why check conflicting evidence before restricting to ranked candidates?
- How would you preserve provenance if a model paraphrases the answer?
- When should the system ask for clarification instead of abstaining?

For the next increment, build a bounded context contract and local model
adapter, validate model outputs against canonical evidence, and measure
generation/failure behaviour. Do not score the held-out questions during tuning.
See the project architecture and evaluation strategy for the remaining gates.

## Increment 7.2 - Bounded context and optional local model

A context window is finite. Sending every retrieved passage wastes inference
work and can truncate fee qualifiers, year labels, or deadlines. We pack
whole, already-validated records in round-robin order across answerable slots.
The packed JSON is measured in UTF-8 bytes; this avoids undercounting
non-ASCII characters but is not an exact model-token budget. We configure an
8192-token context and bounded generation, and must later measure actual
token usage with the chosen model. Incomplete packing skips inference entirely.

```mermaid
flowchart TD
    B[Deterministic grounded baseline] --> P[Bounded context]
    P --> O[Local Ollama JSON schema]
    O --> V[Validate selected evidence and slot coverage]
    V -->|Valid| C[Canonical claim rendering]
    V -->|Invalid or unavailable| B
```

An LLM is a probabilistic next-token predictor. Schema constraints restrict
output shape but do not guarantee truth: a valid JSON ID may still reference
the wrong evidence. We validate against the packed IDs and require every
answerable slot to retain support. We never execute tools or render model-written
factual prose. This makes the model's first role intentionally narrow: choosing
between corroborating evidence records. The deterministic baseline remains the
fallback even if the model refuses a valid fact or produces unsupported prose.

Context packing stores at most 20 records and reserializes the bounded payload
for each candidate; roughly O(N * B) work for N candidate records and byte
budget B, excluding baseline retrieval. This simple approach is appropriate for
the frozen corpus. An incremental serializer or token-aware packing is a future
optimization. The adapter fixes the endpoint to loopback, disables environment
proxy use and redirects, and bounds response bytes; HTTP timeouts are
per-operation, not a strict request-wide deadline. The selected Ollama service
and installed model are still trusted local dependencies.

Read the [Ollama structured-output guide](https://docs.ollama.com/capabilities/structured-outputs)
for the JSON schema API. Run model-assisted QA with the README command after
starting the local service and selecting an installed local model. The mocked
transport exercises response parsing, invalid IDs, incomplete coverage, extra
generated claims, redirects, truncation, failure and fallback without a GPU.

Knowledge check: Why is structured JSON not equivalent to a verified claim?
Why does record truncation risk changing factual meaning? What is the
difference between a UTF-8 byte budget and tokenizer-based context accounting?

Exercise: Add a second valid source with identical fee evidence. Have a mock
selector choose that source, then try an invented evidence ID and inspect the
fallback. Next, implement a question-to-slot proposal contract with independently
confirmed scope so that natural-language users do not have to write JSON.

## Increment 7.3 - Resolve questions before retrieval

Natural-language input is not a database query. The string "MSc AI" may
identify a named course at one university but be ambiguous at another.
"Indian student" describes nationality, not fee status; "September 2027"
contains month specificity that the corpus cannot independently establish.
Matching tokens to a relevant passage would silently invent these scope facts.

The deterministic parser matches a complete, bounded single-fact grammar.
Aliases map to a known university, programme and fact type. The programme
must be exact within the selected university. Audience and year are parsed
separately; null requires explicitly requesting unspecified/undated source
evidence. The parser emits either an AnswerRequest or structured
clarifications, without exposing a raw query to the model. Any resolved
request travels through the existing evidence gate. Unsupported or ambiguous
requests never invoke the model.

```mermaid
flowchart TD
    Q[Single-fact question] --> R[Bounded grammar and aliases]
    R -->|Unclear or unsupported| C[Clarification or unsupported response]
    R -->|Explicit scope| S[Typed fact slot]
    S --> G[Grounded evidence gate]
    G --> A[Verified answer or abstention]
```

With a fixed alias set and 500-character input cap, each parse operates on
bounded input; the regex includes variable-length matching so it is not
claimed to be asymptotically linear on arbitrary unbounded text. An alias
lookup is constant average time; matching programme aliases scans at most
six programmes. The primary trade-off is high precision within a small
supported grammar versus reduced recall for arbitrary question phrasing.
A future model-based semantic resolver may propose slots, but it must
retain explicit confirmation for ambiguity and unsupported qualifiers.

Exercise: Extend the grammar for a common paraphrase without weakening
negation or multi-programme rejection. Add a test proving an unsupported
fee-status claim cannot reach the QA or model stage.

## Increment 7.4 - Diagnose the whole pipeline

A retrieval benchmark measures whether a relevant record appears among the
candidates. A question-answering benchmark measures whether the user receives
the right fact and citation. We ran the original development questions through
the entire currently available natural-language path. Separately, supplying
gold scope isolates retrieval and answer rendering; it is an oracle diagnostic,
not a deployable natural-language result.

The evaluator scores each supported gold unit against canonical heading/body,
scope and verified provenance, rather than trusting the model or the output's
status. A true but irrelevant claim can be faithful while still failing answer
correctness. A canonical claim with a missing citation can be factual but
unfaithful to its supplied evidence. A missing output is a missed supported
unit, not a successful abstention. Zero emitted claims means citation precision
has an empty denominator, not a perfect score.

The 30 original questions exceeded the current parser grammar, and zero of
the 33 supported units were answered. Supplying known scope and complete
evidence produced all 33 units. Replaying ranked candidates showed that an
insufficient candidate list causes a missing unit instead of a guessed claim.
Five synthetic explicit-slot requests verified correct abstention reasons.

The scoring implementation scans trusted passages per emitted claim: O(C * N)
for C claims and N passages, excluding serialization and hashing. For this
small snapshot the scan is intentional; a precomputed mapping keyed by
scope and canonical value would reduce repeated work. Citation lookups are
hash-map membership operations. Exact canonical matching cannot assess
free-form paraphrases or semantic entailment.

Interview question: why is 100% citation precision meaningless when there
are no emitted claims? Why is measuring exact gold-scope answer rendering
different from using gold labels to tune a deployed query resolver?

Exercise: try a controlled parser improvement on development data and
report the change in supported-unit recall alongside unsupported claims.
Keep the held-out split untouched.

## Phase 7 closeout

The final adapter also supplies an evidence-ID enum in the model's response
schema. Application-side validation still checks membership and coverage for
every answered slot. The [closeout report](../../benchmarks/phase7/REPORT.md#phase-7-closeout)
shows how those checks behave with a live model, a synthetic instruction at
the prompt boundary, and a missing model. The unfiltered ranking replay uses
the original question text to resolve scope before applying saved candidates.
