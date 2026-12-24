# Phase 2 source registry

The [machine-readable registry](../university_intelligence/ingestion/sources.json) contains 25 stable source IDs. Each entry gives the evidence category, exact retrieval URL, a main-content selector and, where it differs, the canonical citation URL reported by the page. The [Phase 0 inventory](DATA_STRATEGY.md) describes the original 22 pages. The planned refresh cadence is weekly, with on-demand checks for time-sensitive sources. Phase 2 uses an explicit command.

## Qualification on 24 December 2026

Requests used the published `UKHEIntelligence/0.1` crawler identity, one request at a time per origin and at least two seconds between requests on an origin. All 25 pages were allowed by the observed robots rules and returned HTTP 200 HTML without an HTTP redirect. The checks read each response in memory. They kept no HTML, excerpts, applicant data or logs containing page bodies in the repository.

| Origin | Robots observation | Source review |
| --- | --- | --- |
| Leeds course search | HTTP 200 with an empty disallow rule | L01–L02 use the course body. The page heading may sit outside that body. |
| Leeds main site | HTTP 200 with an empty body | L03–L07 cover applying, India guidance, English requirements, fees and an award. L09 is the separate India qualifications route. L04 and L09 share canonical identity but are distinct representations. |
| Leeds catalogue | HTTP 404 | L08 is historical and L10 is a labelled 2027/28 catalogue entry. Their URL year parameters must be preserved. Catalogue markup lacks the modern Leeds main landmark. |
| Birmingham | HTTP 200 with path restrictions | B01 and B02 retain `location=India`. The site omits the parameter in its canonical link. B08 records the default representation as a comparison. The India guide has a separate legacy template. |
| York | HTTP 200 with path restrictions | Y01–Y07 expose programme, fee, application, country, English and scholarship content. They returned both ETag and Last-Modified. |

The source check established availability and document identity. Year strings in headings or navigation alone cannot establish applicability for every field. Preserve course labels, historical entries, table rows and query variants for later scope review. Some checked Leeds and Birmingham pages did not provide validators, so detecting repeat content requires fetching and comparing fingerprints.

## Collection and retention decision

The live mode will collect access metadata and fingerprints and discard the HTML after parsing in memory. The reviewed site statements do not provide a general licence for distributing a collected corpus. York limits downloads to personal, non-commercial reference and restricts reproduction. Birmingham reserves rights except where use is permitted by law. The Leeds guidance concerns permission to reuse website material. Private offline replay accepts only user-supplied HTML that the operator is authorised to retain. The public repository contains the registry and synthetic tests. Reassess origin policies before enabling retained live copies or public excerpts. [Leeds website regulations](https://comms.leeds.ac.uk/websites/website-regulations/) · [Birmingham website legal information](https://www.birmingham.ac.uk/legal/website) · [York legal statements](https://www.york.ac.uk/about/legal-statements/)

[Leeds main robots](https://www.leeds.ac.uk/robots.txt) · [Leeds course robots](https://courses.leeds.ac.uk/robots.txt) · [Leeds catalogue robots](https://catalogue.leeds.ac.uk/robots.txt) · [Birmingham robots](https://www.birmingham.ac.uk/robots.txt) · [York robots](https://www.york.ac.uk/robots.txt)
