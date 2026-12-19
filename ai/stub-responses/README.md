# Fictional contract response examples

These fixtures are wholly fictional integration examples.
They contain no real scan content or retrieved evidence.
Confidence values are placeholders, without evaluation meaning.
Do not use these fixtures as training data or evaluation evidence.

safe, suspicious, dangerous, unsure and failed-agent demonstrate
text/link response bodies with ocrText null.

failed-agent demonstrates an isolated agent failure in an HTTP 200
Unsure response. It is distinct from a service-level error.

empty-ocr demonstrates an HTTP 200 image response with confidence 0,
category null, empty ocrText and all four agents Skipped.

Error response HTTP status mapping follows ai/openapi.yaml.

sources is empty because these examples claim no retrieved evidence.
Backend 2 owns the executable Backend development stub.

## UX preview

Use [the fictional Suspicious response](../tests/fixtures/ux/suspicious-with-source.json)
to preview two Arabic reasons and a source without a link. The source is
invented for layout testing only. Keep this example out of the standard
stub sets, retrieval data, training data and evaluation evidence.
