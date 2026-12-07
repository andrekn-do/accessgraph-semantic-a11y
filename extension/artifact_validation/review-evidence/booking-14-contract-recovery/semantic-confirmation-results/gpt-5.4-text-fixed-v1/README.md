# Frozen Booking 14-case semantic confirmation

This results directory records a paired, non-blind controlled-case model
experiment, not human assessment, case approval, or activation. The committed
request checkpoint is unchanged. Request digests identify the exact serialized
body sent using the production transport. The model alias is pinned by the
request; each response records the provider-reported model separately.

An attempts record is written before submission. The raw directory retains
the decoded provider response envelope without request headers. The results
directory records production parser output and operational status. Only a
parsed result contributes to semantic counts. A transport or parse failure
stops the run; unattempted cases have no verdict. There are no retries.

See experiment-config.json for fixed settings, summary.json for outcomes and
checkpoint-index.json for result-file digests.
