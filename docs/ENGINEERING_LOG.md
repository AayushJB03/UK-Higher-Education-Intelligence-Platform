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
