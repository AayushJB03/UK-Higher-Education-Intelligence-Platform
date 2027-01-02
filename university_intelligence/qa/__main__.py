"""Run grounded QA against a frozen evidence corpus."""

import argparse
import sys
from pathlib import Path

from university_intelligence.qa.context import DEFAULT_CONTEXT_BYTES
from university_intelligence.qa.grounded import AnswerRequest, answer
from university_intelligence.qa.model_answer import answer_with_model
from university_intelligence.qa.ollama import OllamaSelector
from university_intelligence.qa.question_answer import answer_question
from university_intelligence.retrieval.corpus import Corpus


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("corpus", type=Path)
    parser.add_argument("request", type=Path, nargs="?")
    parser.add_argument(
        "--question",
        help="resolve a natural-language fact request or supported comparison",
    )
    parser.add_argument("--candidate", action="append", help="restrict evidence by ID")
    parser.add_argument("--ollama-model", help="use an installed local model")
    parser.add_argument("--context-bytes", type=int, default=DEFAULT_CONTEXT_BYTES)
    args = parser.parse_args()
    if (args.request is None) == (args.question is None):
        parser.error("provide exactly one request file or --question")
    try:
        corpus = Corpus.model_validate_json(args.corpus.read_bytes())
        candidates = tuple(args.candidate) if args.candidate is not None else None
        if args.question is not None:
            selector = OllamaSelector(args.ollama_model) if args.ollama_model else None
            response = answer_question(
                corpus,
                args.question,
                selector=selector,
                candidate_ids=candidates,
                max_context_bytes=args.context_bytes,
            )
            print(response.model_dump_json(indent=2, ensure_ascii=True))
        else:
            request = AnswerRequest.model_validate_json(args.request.read_bytes())
            if args.ollama_model:
                assisted = answer_with_model(
                    corpus,
                    request,
                    OllamaSelector(args.ollama_model),
                    candidate_ids=candidates,
                    max_context_bytes=args.context_bytes,
                )
                print(assisted.model_dump_json(indent=2, ensure_ascii=True))
            else:
                result = answer(corpus, request, candidate_ids=candidates)
                print(result.model_dump_json(indent=2, ensure_ascii=True))
    except (OSError, ValueError):
        print("Invalid corpus, request or model configuration", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
