"""Replay saved development rankings through grounded QA; never read held-out labels."""

import json
import platform
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path

from university_intelligence.qa.evaluate import RankingArtifact, evaluate, passage_slot
from university_intelligence.qa.grounded import AnswerRequest, FactSlot, answer
from university_intelligence.retrieval.corpus import Corpus
from university_intelligence.retrieval.evaluate import Dataset

HERE = Path(__file__).resolve().parent
PHASE6 = HERE.parent / "phase6"
RANKINGS = {
    "fts": PHASE6 / "fts-run.json",
    "dense": PHASE6 / "dense-run.json",
    "rrf": PHASE6 / "rrf-10-run.json",
    "scoped_fts": PHASE6 / "scope/fts-both-run.json",
    "scoped_dense": PHASE6 / "scope/dense-both-run.json",
    "scoped_rrf": PHASE6 / "scope/rrf-both-run.json",
    "scoped_fts_minilm": PHASE6 / "rerank/fts-minilm-run.json",
    "scoped_dense_minilm": PHASE6 / "rerank/dense-minilm-run.json",
}


def abstention_cases(corpus: Corpus) -> dict[str, object]:
    york = next(p for p in corpus.passages if "/york-ai/2027/" in p.id)
    slot = passage_slot(york)
    leeds = FactSlot(
        university="leeds",
        programme="leeds-advanced-computer-science-ai",
        entry_year=2027,
        audience="international",
        kind="application_fee",
    )
    conflicting = york.model_copy(
        update={
            "id": york.id.replace("Y03", "Y99"),
            "body": "Synthetic conflicting fee.",
            "provenance": york.provenance.model_copy(update={"source_id": "Y99"}),
        }
    )
    conflicted = Corpus(
        passages=tuple(sorted((*corpus.passages, conflicting), key=lambda p: p.id))
    )
    cases = [
        ("wrong_year", corpus, slot.model_copy(update={"entry_year": 2028}), None),
        (
            "audience_mismatch",
            corpus,
            slot.model_copy(update={"audience": "home"}),
            None,
        ),
        ("missing_fact", corpus, leeds, None),
        ("not_retrieved", corpus, slot, ()),
        ("conflicting_evidence", conflicted, slot, (york.id,)),
    ]
    rows = []
    for reason, source, requested, candidates in cases:
        result = answer(
            source, AnswerRequest(slots=(requested,)), candidate_ids=candidates
        )
        unit = result.results[0]
        rows.append(
            {
                "expected_reason": reason,
                "correct": (
                    unit.status == "abstained"
                    and unit.reason == reason
                    and unit.claim is None
                ),
                "output": result.model_dump(mode="json"),
            }
        )
    return {
        "correct": sum(bool(row["correct"]) for row in rows),
        "total": len(rows),
        "rows": rows,
    }


def write_artifact(path: Path, output: dict[str, object]) -> None:
    path.write_text(
        json.dumps(output, ensure_ascii=True, indent=2) + "\n", encoding="utf-8"
    )


def main() -> None:
    parser = ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument(
        "--natural-output", type=Path, help="write only the natural-language run"
    )
    group.add_argument(
        "--natural-replay-output",
        type=Path,
        help="replay only unfiltered rankings through the natural-language path",
    )
    args = parser.parse_args()
    corpus = Corpus.model_validate_json(
        (HERE.parent / "phase4/corpus.json").read_bytes()
    )
    dataset = Dataset.model_validate_json(
        (HERE.parent / "phase4/development.json").read_bytes()
    )
    root = HERE.parent.parent
    source_paths = [
        *sorted((root / "university_intelligence/qa").glob("*.py")),
        Path(__file__).resolve(),
    ]
    metadata = {
        "corpus_id": corpus.id,
        "development_sha256": sha256(dataset.model_dump_json().encode()).hexdigest(),
        "python": platform.python_version(),
        "source_sha256": {
            p.relative_to(root).as_posix(): sha256(p.read_bytes()).hexdigest()
            for p in source_paths
        },
    }
    if args.natural_replay_output is not None:
        arms: dict[str, object] = {}
        artifact_hashes: dict[str, dict[str, str]] = {}
        for ranker in ("fts", "dense", "rrf"):
            path = RANKINGS[ranker]
            raw = path.read_bytes()
            artifact_hashes[ranker] = {
                "file": path.relative_to(HERE.parent).as_posix(),
                "sha256": sha256(raw).hexdigest(),
            }
            ranking = RankingArtifact.model_validate_json(raw)
            for depth in (3, 5):
                run = evaluate(
                    corpus, dataset, mode="natural", ranking=ranking, depth=depth
                )
                rows = run.pop("rows")
                assert isinstance(rows, list)
                arms[f"{ranker}@{depth}"] = {
                    **run,
                    "per_question": [
                        {key: row[key] for key in ("id", "resolution", "score")}
                        for row in rows
                    ],
                }
        write_artifact(
            args.natural_replay_output,
            {
                "experiment": "phase7-qa-natural-unfiltered-replay-v1",
                **metadata,
                "ranking_artifacts": artifact_hashes,
                "held_out_scored": False,
                "arms": arms,
            },
        )
        return

    natural = evaluate(corpus, dataset, mode="natural")
    if args.natural_output is not None:
        write_artifact(
            args.natural_output,
            {
                "experiment": "phase7-qa-development-natural-v1",
                **metadata,
                "held_out_scored": False,
                "natural": natural,
            },
        )
        print("natural_original", json.dumps(natural["overall"]))
        return

    gold_replay_arms = {
        "natural_original": natural,
        "oracle_scope_all_evidence": evaluate(corpus, dataset, mode="gold_scope"),
    }
    artifact_hashes = {}
    for label, path in RANKINGS.items():
        raw = path.read_bytes()
        artifact_hashes[label] = {
            "file": path.relative_to(HERE.parent).as_posix(),
            "sha256": sha256(raw).hexdigest(),
        }
        ranking = RankingArtifact.model_validate_json(raw)
        for depth in (3, 5):
            gold_replay_arms[f"{label}@{depth}"] = evaluate(
                corpus, dataset, mode="gold_scope", ranking=ranking, depth=depth
            )
    abstention = abstention_cases(corpus)
    output: dict[str, object] = {
        "experiment": "phase7-qa-development-v1",
        **metadata,
        "ranking_artifacts": artifact_hashes,
        "protocol": {
            "natural": "Original development text, no supplied scope or candidate IDs",
            "oracle_scope": "Gold evidence IDs determine slots; not end-to-end QA",
            "replay": "Gold scopes and saved top-k candidates; no live inference",
            "abstention": "Five independent synthetic explicit-slot cases",
            "held_out_scored": False,
        },
        "arms": gold_replay_arms,
        "abstention": abstention,
    }
    write_artifact(HERE / "development-qa-run.json", output)
    for name, data in gold_replay_arms.items():
        print(name, json.dumps(data["overall"]))
    print(
        "abstention",
        abstention["correct"],
        "/",
        abstention["total"],
    )


if __name__ == "__main__":
    main()
