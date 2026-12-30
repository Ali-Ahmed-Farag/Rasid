# OCR Dependency License Review

Task: DS-T-014
Status: Accepted for development and integration. Production and redistribution approval pending.

| Component | Version | Declared license |
|---|---|---|
| Tesseract OCR | 5.5.0-1+b1 | Apache-2.0, MIT |
| Arabic traineddata package | 1:4.1.0-2 | Apache-2.0 |
| English traineddata package | 1:4.1.0-2 | Apache-2.0 |
| DejaVu Fonts | 2.37-8 | GPL-2+, Bitstream Vera |
| Pillow | 13.0.0 | MIT-CMU |

## Evidence

- Installed Debian package copyright metadata.
- Installed Pillow package license metadata.
- Local OCR execution without network access.

## Constraints

- Fonts are currently used for synthetic test images.
- Preserve applicable copyright and license notices.
- Review transitive dependencies before distribution.
- Tesseract remains a provisional engine candidate.
- Final production and redistribution approval is pending.


## OQ-09 decision — 2026-12-30

Backend accepts the recorded components and licenses
for development and integration within DS-T-014 v1.

The existing inventory and license notice obligations
remain applicable.

Production and redistribution acceptance remain pending.

See ../closure-reports/DS-T-014_CLOSURE_REVIEW.md.
