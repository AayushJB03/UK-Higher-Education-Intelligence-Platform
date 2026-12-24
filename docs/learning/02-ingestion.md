# Phase 2 · Official-source ingestion

A public URL identifies a location, and query parameters can select different representations at that location. Birmingham's India view records its own fetch URL and validators even though it shares a canonical link with the default view. This preserves the evidence trail for later scope decisions.

## From URL to local record

1. The CLI selects registered IDs. The fetcher checks the exact host, resolves public addresses, loads robots rules for the crawler identity, and spaces requests at least two seconds apart per origin. It applies stricter supported robots directives. Unexpected redirects stop the source check so a changed path or country scope can be reviewed.
2. A previous accepted ETag becomes `If-None-Match`. In its absence, a Last-Modified value becomes `If-Modified-Since`. A 304 advances the check timestamp while preserving the last retrieval timestamp and both content hashes. A failed HTTP or parse check leaves the accepted record intact.
3. For a successful HTML response, the parser selects the reviewed content region and removes common site chrome and scripts. It preserves text, heading order, links, table rows, header cells and spans. The raw hash covers HTTP-decoded response bytes. The normalized hash covers cleaned text and structure. Different raw hashes with equal normalized hashes indicate markup or other discarded-content changes.
4. The CLI writes metadata atomically and records per-source outcomes and individual HTTP attempts in a JSON Lines run journal. Approved local HTML replay writes content-addressed raw blobs and parsed JSON under a private state directory. Replay creates no live validation record.

The HTTP client streams into a bounded buffer of at most 2 MiB for a page and 512 KiB for robots. One page's DOM is held in memory at a time. Parsing scales with document size and markup depth. Each hash makes a linear pass over its input. A small sequential crawler avoids the coordination costs of a queue or worker pool and keeps diagnostics simple. If the corpus grows, measure throughput and publisher constraints before introducing concurrency.

## Try it yourself

Create a synthetic HTML file outside the project with a title, a `<main id="main">` element, a heading reading “Fees for 2027/28”, and a table with one row. Replay it as Y03. Add a navigation menu and replay again, then change the fee cell and replay a third time. Compare the raw and normalized hashes in the parsed JSON. The menu edit should change only the raw hash. The fee edit should change both.

- Why does a 304 count as a successful check even when no new document was retrieved?
- Why should the CLI keep previous validators if a 200 response fails parsing?
- Which parts of the layout are preserved for reconstructing an evidence locator later?
- How could a more sophisticated change detector handle a cosmetic change within the selected content region?

[Source qualification](../SOURCE_REGISTRY.md) · [Robots Exclusion Protocol](https://www.rfc-editor.org/rfc/rfc9309.html) · [HTTP conditional requests](https://www.rfc-editor.org/rfc/rfc9110.html#name-conditional-requests)
