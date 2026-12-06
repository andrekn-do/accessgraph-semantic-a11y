# Generic authoritative graph-reference approval

Status: `IMPLEMENTED_PENDING_INDEPENDENT_REVIEW`

This checkpoint introduces `graph-reference-approval-v1`, an
application-independent record for an authoritative decision about one exact
graph reference. It adds a read-only validator and synthetic focused tests. It
does not create an authoritative approval record, configure a reference, add a
graph requirement, select a case, or modify active policy.

## Why a generic record is needed

The established mechanisms each represent a narrower lifecycle object:

- initialized-reference authorization is coupled to initialized references and
  their production configuration;
- transformed-reference approval authorizes reviewed transformations and is
  limited to the Course and Finance applications;
- frozen-source technical approval represents a specialized two-reference
  Course/Finance set and its initializer;
- `artifact-contract-review-v1` approves a case contract, not an independently
  acquired graph reference.

Renaming any of those formats would misstate the evidence and preserve its
application assumptions. The new schema instead models one concept: an
authoritative decision about one immutable graph reference, independently of
whether that reference is configured or active.

## Record and binding model

The schema is
`extension/artifact_validation/schemas/graph-reference-approval-v1.schema.json`.
It requires:

- a version and unique approval identifier;
- one reference ID with exact case, application, and profile ownership;
- a proposal identifier, repository-relative path, and SHA-256;
- explicit source state, destination state, routes, canonical identities, and
  transition action;
- a pointer-bound source revision;
- a technical outcome and digest-bound technical result;
- one or more digest-bound evidence artifacts;
- an acquisition-method classification, pointer-bound provenance identities,
  and one or more digest-bound provenance artifacts;
- a pointer-bound independent-review outcome and review basis; and
- an authoritative decision with reviewer identity, role, authority basis,
  timestamp, rationale, and explicit limitations.

Every proposal-bound value is compared to the digest-verified proposal. Every
artifact binding verifies both the file bytes and the proposal's recorded
digest through a JSON Pointer. Relative artifact paths must remain inside the
repository; retained external packages may be bound with absolute paths.
Binding names are unique within a record, and set validation rejects duplicate
approval identifiers or duplicate reference ownership.

Proposal loading uses one immutable byte buffer. The validator reads the
proposal exactly once, computes its SHA-256 from those bytes, and decodes JSON
from the same bytes. This closes the original two-read race in which a proposal
could be replaced after hashing but before parsing. A deterministic regression
test replaces the on-disk proposal at the decode boundary and confirms that the
validator still parses only the previously read, digest-verified bytes.

`APPROVED`, `REJECTED`, and `NEEDS_ADDITIONAL_EVIDENCE` are separate decisions.
Only `APPROVED` requires technical `PASS`, a passing independent review, and a
proposal lifecycle status of `TECHNICALLY_CHECKED` plus
`READY_FOR_APPROVAL`. Readiness is never converted into approval.

## Canonical identity

Both source and destination canonical identities are mandatory fields. A value
is either JSON `null` or a nonempty string. Missing and empty-string identities
are invalid. Exact proposal comparison means `null` is a concrete recorded
value, never a wildcard, and cannot be replaced with an invented identity.

## Validator and CLI

The production module is `extension.tools.graph_reference_approvals`:

```text
python -m extension.tools.graph_reference_approvals validate \
  --approval <approval-record.json> \
  --repo-root <repository-root>
```

Successful validation reports
`VALID_AUTHORITATIVE_REFERENCE_APPROVAL`. The validator only reads the schema,
approval, proposal, and explicitly bound artifacts. It does not import or read
the active reference registry, graph requirements, manifests, or current
policy. It does not run acquisition and writes no files. The status therefore
does not mean `REFERENCE_ACTIVE` or `CASE_ACTIVATED`.

## Provenance and authority boundaries

Provenance is intentionally generic. Repository capture, external packages,
initialized-reference workflows, and other independently reviewed acquisition
methods can supply their own method, identities, and digest-bound artifacts.
This layer verifies immutable bindings; it does not duplicate each acquisition
system's semantic or package validator.

Reviewer identity, role, authority basis, timestamp, rationale, and limitations
are mandatory. The repository has no general cryptographic reviewer-identity
mechanism, so structural validation does not authenticate a person or verify a
digital signature. Records must not claim cryptographic authentication unless a
separate mechanism actually supplies it.

The focused fixtures are explicitly synthetic and live only under pytest
temporary directories. They include no real reviewer, approval identifier, or
reference decision. In particular, this checkpoint does not approve any of the
four pending Booking Batch C references.

## Verification and limitations

Focused tests cover Booking, Checkout, and initialized-reference-shaped
provenance; all three decisions; explicit `null` and nonempty canonical values;
proposal, ownership, transition, technical, evidence, and provenance
substitution failures; duplicate ownership; unknown activation fields;
registry independence; and read-only execution.

The focused suite also reproduces proposal replacement between byte acquisition
and decoding. The replacement remains on disk while validation succeeds against
the original immutable buffer, proving that parsing does not reopen the file.

The deterministic TOCTOU regression was also executed against the previous
two-read validator. It exited with code 1 because that implementation hashed the
original proposal but parsed the replacement bytes. This expected failure
reproduces the independently identified vulnerability; it is evidence of the
old implementation's defect, not a failure of the corrected implementation.

Corrected verification results are:

| Verification | Result |
| --- | ---: |
| TOCTOU regression | 1 passed |
| Complete generic approval suite | 40 passed |
| Combined generic and compatibility suite | 140 passed |

The combined run consists of the 40 generic tests plus 100 compatibility tests.
The standalone regression and complete generic run overlap with that selection
and are not added to it as distinct tests.

The graph-reference approval schema was not modified during the TOCTOU
correction and remains byte-identical. Its SHA-256 is
`fcf672cb43907456140f1f7a8b671b090dce9762c4828bcee2a69778f14116b0`,
and its Git blob is `68503f9fc13aa9ad037c4949a942863913f7b47c`.
Its application-independent structure and semantics remain unchanged.

The validator deliberately treats each technical, evidence, provenance, or
review artifact as an opaque digest-bound input. Its originating workflow
remains responsible for validating that artifact's internal domain semantics.
Absolute external paths are reproducible only while the exact retained package
is available at the declared location. Reviewer authentication remains an
organizational control rather than a cryptographic guarantee.

The next step is an independent architecture and schema review. Actual Booking
reference decisions, any configuration changes, and policy activation require
separate explicit authorization.
