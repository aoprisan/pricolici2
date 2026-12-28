# Open questions

Anything not verified against a primary source is listed here instead of being guessed in code.

## Access to the specifications (checked 2026-12-28)

| Needed for | Documents | State |
|---|---|---|
| Phase 1 | NVMe Base 2.4 | public PDF, downloaded and readable |
| Phase 1 | NVM Command Set 1.3 | linked publicly, not downloaded yet |
| Phase 2 | ATA ACS | t13.org is reachable and its proposals are public; no full ACS draft found yet |
| Phase 3 | SPC, SBC, SAT | t10.org asks for a visitor's details before a download; the maintainer has to fetch them |

Specification documents are not committed to this repository.

## To decide

1. **Which revisions to cite.** Proposed for NVMe: Base 2.4 and NVM Command Set 1.3. Drives built to an
   older revision leave newer fields as zero, which is not the same as reporting zero.

## Fields left out

None yet: no protocol field has been decoded.
