# Phase 3 · Versioned facts in PostgreSQL

## How observation becomes a current fact

The import selects a registered representation, reads its official HTML in memory, builds the Phase 2 parse, and applies source-specific rules. A rule must establish the value and its scope. Leeds supplies total tuition in course key facts. Birmingham requires the international course tile, matching fee amount, and annual billing statement. York's fee schedule uses its year and audience heading, named programme, and adjacent full-time amount. A separate York policy gives application deadlines with exceptions. The Birmingham application policy explicitly supports a zero application fee. The course fee and deposit never supply that zero.

| Relation | Responsibility |
| --- | --- |
| `source_document`, `source_version` | Stable registered representation, source URLs, title and immutable response fingerprint. |
| `extraction_batch` | One derivation per version, parser, extractor and live or replay mode. |
| `fact_observation` | One typed value per field and scope in that batch. Currency uses integer minor units. Dates use ISO dates and IELTS scores use exact decimal strings. |
| `evidence_excerpt`, `fact_evidence` | Source-relative locator and excerpt fingerprint, plus links to all evidence needed by a fact. The database references enforce matching batches. |
| `source_observation`, `source_publication` | Time-stamped observations and the current accepted batch for each source and mode. |

The importer locks the source row, inserts the version and extraction batch if needed, stores the facts and evidence, and updates the publication pointer together. Concurrent writers to distinct sources can proceed independently. A late import can add history while the current pointer continues to reference the later observation. Repeat attempts preserve the original facts and evidence. The observation time represents when the source was seen. The entry year represents the period specified by the material.

The checkout and database contain no collected HTML or excerpt bodies. Live provenance consists of URLs, fingerprints, locators and extracted values. Replays have a separate publication scope and require an explicit observation timestamp. To retain a locally authorised snapshot, use the [Phase 2 replay command](02-ingestion.md). A locator can become harder to verify after a publisher revises a page unless an authorised copy was retained.

## Scope and verification

Seven extraction rules cover two Leeds courses, two Birmingham courses plus the Birmingham application policy, and York's fee and deadline schedules. They currently cover tuition, IELTS thresholds, an explicit application-fee waiver and selected application deadlines. The scope of Birmingham's IELTS rule remains undated in storage. York's university-level deadlines retain their course-specific exception, and the international rule records the online-course exclusion. These records have an `extracted` status. They are inputs for later cross-source verification.

The predicate and evidence checks were exercised directly on the official pages. Representative checks matched total tuition for Leeds, annual tuition and the fee waiver for Birmingham, and the two separate annual tuition entries and international deadline for York. [Leeds course](https://courses.leeds.ac.uk/i537/advanced-computer-science-artificial-intelligence-msc) · [Birmingham course](https://www.birmingham.ac.uk/study/postgraduate/subjects/computer-science-and-data-science-courses/artificial-intelligence-machine-learning-msc?location=India) · [Birmingham policy](https://www.birmingham.ac.uk/study/postgraduate/taught/apply) · [York fee schedule](https://www.york.ac.uk/study/postgraduate-taught/fees/international/) · [York application guide](https://www.york.ac.uk/study/postgraduate-taught/apply/)

The database tests check migration round trips and schema drift. They also exercise duplicate imports, an out-of-order observation, concurrent writers, a rejected candidate after another candidate fact was already written, and isolation between live and replay reads. [Set up and run a structured import](../../README.md#store-structured-facts-in-postgresql)

## Exercise

Use an authorised or synthetic York fee document with the expected heading and two programme rows. Replay it with an explicit date, then replay the same input and timestamp. Change one amount and use a later observation time. Re-run the original version with an earlier observation time and inspect the replay publication.

1. Which identifiers should stay the same on the exact retry?
2. Why does the earlier observation retain a historical record while the later amount remains current?
3. What failure could a PostgreSQL uniqueness constraint catch even if the Python process already validated the data?
4. Which value is still unknown when an application source discusses a deposit and omits any application fee?
