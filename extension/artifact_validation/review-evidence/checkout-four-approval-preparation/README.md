# Checkout Four-Case Approval Preparation

This inactive checkpoint prepares formal review inputs for exactly
`co-sem-097`, `co-sem-112`, `co-sem-129`, and `co-sem-139`. Their technical
contracts and retained clean/seeded evidence passed strict isolation review,
and their committed semantic assessments were independently reviewed. Every
proposal remains `pending-formal-decision`; preparation is not approval or
activation.

`co-sem-097` preserves both reciprocal image candidates because each image
affirmatively describes the opposite product. `co-sem-112` likewise preserves
both tab candidates: their stable `aria-controls` relationships are correct,
but each accessible label names the other controlled panel. `co-sem-129`
retains the coordinated English/Spanish pressed-state contradiction even though
candidate recovery emits one case-level candidate.

`co-sem-139` remains MODERATE confidence. Its seeded cue contradicts the
supervisor-provided exact narration transcript at cue 4 (13.4-16.8), but no
independent audio transcription or waveform verification was performed. The
proposal does not claim independent spoken-audio confirmation.

Reviewed contract copies are byte-identical to their committed pending sources.
Mappings point to the existing bounded evidence rather than copying the 72-file
technical checkpoint again. All cohorts, manifests, and mappings remain
inactive and are absent from the 253-case current policy. The 103 committed
Checkout approvals and 29 approved inactive cases are predecessors and remain
unchanged. A future four-case PASS decision could raise those counts to 107 and
33 respectively, while active membership would remain 253 until activation.

Focused reproduction:

```powershell
python -m pytest extension/tests/test_checkout_four_approval_preparation.py -q
```
