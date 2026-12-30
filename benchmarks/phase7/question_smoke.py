"""Save reproducible natural-language QA examples (synthetic, not held-out)."""

import json
from pathlib import Path

from university_intelligence.qa.question_answer import answer_question
from university_intelligence.retrieval.corpus import Corpus

HERE = Path(__file__).resolve().parent
QUESTIONS = (
    "What is the tuition fee for MSc AI at York "
    "for international including EU applicants in 2027?",
    "What is the tuition fee for MSc AI at York "
    "for international including EU applicants in 2028?",
    "What is the tuition fee for MSc AI at York for Indian students in 2027?",
    "What is the tuition fee for MSc AI at Leeds for international applicants in 2027?",
    "What is the application fee at Birmingham for unspecified in undated?",
)


def main() -> None:
    corpus = Corpus.model_validate_json(
        (HERE.parent / "phase4" / "corpus.json").read_bytes()
    )
    rows = [
        {
            "question": question,
            "result": answer_question(corpus, question).model_dump(mode="json"),
        }
        for question in QUESTIONS
    ]
    (HERE / "question-smoke.json").write_text(
        json.dumps(rows, ensure_ascii=True, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
