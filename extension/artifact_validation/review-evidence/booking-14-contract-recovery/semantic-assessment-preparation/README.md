# Booking recovery text confirmation preparation

Run: booking-14-recovery-text-confirmation-preparation-v1. Status: offline, pending independent prompt review.
This post-thesis extension does not alter the submitted RQ1 evaluation and does
not record model judgments, approve contracts, or activate cases.

The fourteen request artifacts preserve production-rendered text. Ten are
byte-identical to the prior offline preparation. Four were rerendered after
independent review: bs-sem-119, bs-sem-138 and bs-sem-140 now include the
retained empty required value and recorded form submission; bs-sem-130 now
includes the exact linked hint from the retained seeded DOM and accessibility
evidence. The original evidence has not changed.

Each request's request_body.instructions and request_body.input are the
rendered messages. Serialize request_body in file key order using Python
json.dumps(body, ensure_ascii=False).encode("utf-8"), without a newline, to
reproduce the body digest. This is an offline representation; nothing was sent.
The request_body contains no transport headers or credentials.

The paired state excerpts use saved DOM, AX and accessibility context, not a
claim that the clean counterfactual is accessibility-clean. This is a paired,
non-blind controlled-case confirmation experiment: the model sees which run
is seeded but not the expected verdict. Do not treat its results as blind
semantic assessment or independent human judgment. Screenshots are
bound as evidence but not sent to a text provider. Technical PASS is recorded
outside the messages. Batch C preserves the observed benchmark action in both
runs and labels the approved destination context's acquisition action separately.
The original retained runs, snapshots and scores were not modified.

Use only results with parse_status: parsed as model verdicts; do not aggregate
generic runner decision totals. Join results by case and run, not by candidate
ID alone. The supported
verdicts are violation, no_violation and uncertain. A provider failure, timeout,
malformed JSON or schema/parser error is operational, even when the legacy
fallback decision is uncertain. No result or retry was produced by this run.

Read run-config.json for fixed settings, case-manifest.json for the cohort,
context-verification.json for reproduced inputs, and checkpoint-index.json
for file digests. The prior 30 targeted production tests and eight Batch C
negative probes were reused. This delta rerendered only four requests.
Do not use bare judge on the retained candidate files to replay this cohort:
they do not contain this paired projection. A separate authorized task must
review and execute the saved production request bodies, not regenerate candidates.
