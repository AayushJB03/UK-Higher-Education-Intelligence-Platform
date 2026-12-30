"""Size-bounded context containing only evidence that passed the scope gate."""

from dataclasses import dataclass

from university_intelligence.qa.grounded import GroundedAnswer
from university_intelligence.retrieval.corpus import Model

DEFAULT_CONTEXT_BYTES = 4096
MAX_CONTEXT_BYTES = 8192
MAX_CONTEXT_RECORDS = 20


class ContextRecord(Model):
    slot_index: int
    evidence_id: str
    heading: str
    body: str


class ContextPayload(Model):
    records: tuple[ContextRecord, ...]


@dataclass(frozen=True)
class PackedContext:
    payload: str
    evidence_ids: tuple[str, ...]
    # One group per answered slot. Every group must be represented.
    required_groups: tuple[frozenset[str], ...]
    complete: bool

    @property
    def byte_count(self) -> int:
        return len(self.payload.encode("utf-8"))


def pack_context(
    baseline: GroundedAnswer, *, max_bytes: int = DEFAULT_CONTEXT_BYTES
) -> PackedContext:
    """Pack complete records round-robin, never truncating fact qualifiers."""
    if not 64 <= max_bytes <= MAX_CONTEXT_BYTES:
        raise ValueError("context budget must be between 64 and 8192 bytes")
    evidence = {p.id: p for p in baseline.evidence}
    groups = [
        (index, result.evidence_ids)
        for index, result in enumerate(baseline.results)
        if result.status == "answered"
    ]
    records: list[ContextRecord] = []
    chosen: set[str] = set()
    payload = ContextPayload(records=()).model_dump_json(ensure_ascii=True)
    for depth in range(max((len(ids) for _, ids in groups), default=0)):
        for index, ids in groups:
            if depth >= len(ids) or len(records) >= MAX_CONTEXT_RECORDS:
                continue
            passage = evidence[ids[depth]]
            record = ContextRecord(
                slot_index=index,
                evidence_id=passage.id,
                heading=passage.heading,
                body=passage.body,
            )
            trial = ContextPayload(records=(*records, record)).model_dump_json(
                ensure_ascii=True
            )
            if len(trial.encode("utf-8")) <= max_bytes:
                records.append(record)
                chosen.add(passage.id)
                payload = trial
    required = tuple(frozenset(ids) & chosen for _, ids in groups)
    return PackedContext(
        payload=payload,
        evidence_ids=tuple(record.evidence_id for record in records),
        required_groups=required,
        complete=all(required),
    )
