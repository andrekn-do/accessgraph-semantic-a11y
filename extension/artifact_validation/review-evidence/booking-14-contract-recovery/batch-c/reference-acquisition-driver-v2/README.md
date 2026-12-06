# Booking Batch C historical-source acquisition driver v2

Status is `SECURITY_CORRECTED_PENDING_INDEPENDENT_REVIEW`.

This checkpoint corrects the four Major findings and one Minor finding from the
first implementation review of the maintained Booking Batch C v2 acquisition
driver, plus the two remaining security findings from the follow-up review. It
does not contain acquired evidence, a v2 package, a proposal, an approval, a
semantic decision, a loader binding, or a policy activation.

## Explicit invocation

The maintained tool is:

```text
extension/tools/booking_reference_acquisition.py
```

Both locations are mandatory and must be absolute:

```text
--source-repo-root <historical-repository-checkout>
--output-package-root <new-external-package-directory>
```

The output package parent is an existing, dedicated local acquisition
workspace. The tool verifies its Windows ACL but never changes ACLs itself.

`--preflight-only` checks the complete source, dependency, tooling, immutable-v1,
and output-safety boundary without creating the output directory or launching a
browser. There is no fallback to the current working directory, the tool's own
directory, the original v1 package, or a hard-coded successor package.

## Fixed historical source

The caller cannot provide replacement expected hashes. The tool requires:

- repository commit `ce5a0a10a221a57d6103241a1137f28445239f32`;
- Booking subtree `517a65aadffcd65ae9a2f4e2197d657a3368db5c`;
- application path `benchmarks/local-spas/booking-scheduler`;
- an exact Git worktree root and clean Booking application source;
- the tracked application inventory and required Node, Vite, Playwright, and
  Chromium dependencies.

The tool never fetches, pulls, checks out, installs dependencies into, or writes
build output into the supplied checkout. Vite build output and preview logs use
a temporary directory below the new package and are removed before sealing.

## Matching-context recipes

The original approved v1 reference IDs cannot be reused. Approvals and package
bindings authorize those exact identities; changing only a package name would
leave output paths, run names, and benchmark identities colliding with retained
approved evidence.

The stable workflow selector is therefore separate from the acquired reference
ID and output directory:

| Workflow selector | New v2 reference ID | Package output path |
| --- | --- | --- |
| `booking-bs-sem-115-clean-schedule` | `booking-bs-sem-115-clean-schedule-historical-v2` | `payload/references/booking-bs-sem-115-clean-schedule-historical-v2/` |
| `booking-bs-sem-115-clean-services` | `booking-bs-sem-115-clean-services-historical-v2` | `payload/references/booking-bs-sem-115-clean-services-historical-v2/` |
| `booking-bs-sem-124-clean-confirmation` | `booking-bs-sem-124-clean-confirmation-historical-v2` | `payload/references/booking-bs-sem-124-clean-confirmation-historical-v2/` |
| `booking-bs-sem-124-clean-details` | `booking-bs-sem-124-clean-details-historical-v2` | `payload/references/booking-bs-sem-124-clean-details-historical-v2/` |

The four new IDs and paths are mutually unique and disjoint from v1. Validation
rejects selector/reference/output cross-substitution, duplicate identities, and
any attempt to inherit a v1 approval. Each recipe still reaches the clean Review
state with Consultation, June 16, 2026, 09:00, and Jordan Lee's contact details
before taking its transition.

The clean Review-state context, triggers, destinations, canonical `null`, DOM,
AX, screenshot, graph, and metadata capture semantics are unchanged.

## Package contract

The only executable driver copy in a future package is:

```text
payload/acquisition_driver.py
```

It must be byte-identical to the maintained source. Its SHA-256 and path are
recorded in `package-manifest.json` and included in the canonical package tree.
The obsolete v2 path `payload/booking_reference_acquisition.py` is rejected.

Machine-readable acquisition provenance is written to
`provenance/tooling-provenance.json`; the manifest binds that record separately
by path and SHA-256.

## Safety and provenance

The repository-owned execution boundary contains 25 files: the driver, Booking
runner and `spa_process.py`, graph-reference and artifact-isolation tooling,
benchmark registry, focused state/graph/hash/screenshot extraction, accessibility
evidence extraction and schema, the browser extractor, and every Python package
initializer executed while importing those modules. For every file, acquisition
requires a tracked clean path and records the source commit/tree, mode, Git blob,
committed SHA-256, live SHA-256, and exact-byte match. Twenty-four module origins
are checked so an untracked or external shadow module cannot take precedence.

Runtime provenance records and revalidates the Python executable and the full
installed Playwright/Pillow distributions; the exact Node executable; the
application manifest and lockfile; the complete installed Vite package; and the
lockfile-resolved installed runtime dependency closure used by Vite. Each Node
package record includes its name, installed version, resolved location,
lockfile metadata, complete installed-file inventory, and deterministic package
tree SHA-256. The verified Node and Vite CLI paths are used directly for build
and preview; npm is not invoked.

Playwright driver Node and CLI identities remain bound. Chromium provenance
includes the executable, version, and complete installation tree. Immediately
before launch, the executable SHA-256 and installation-tree identity are
rechecked, and Playwright receives that exact executable path explicitly. The
repository has no Python lockfile; installed Python distribution inventories
are bound, but reproducibility still depends on the reviewed local Python
environment.

Preflight records the output workspace's stable identity and verifies a
restrictive ACL while remaining read-only. The current user, SYSTEM, and
Administrators must have inheritable full control. Any other SID may have
read/execute access but may not have write, modify, delete, `WRITE_DAC`, or
`WRITE_OWNER` access. The workspace owner must also be one of the trusted
principals, and the workspace DACL must be protected from later parent-ACL
inheritance. A caller must prepare such a dedicated workspace explicitly; the
tool does not alter arbitrary directory permissions.

Actual acquisition revalidates the workspace identity and ACL, rejects existing
links, junctions, reparse points, protected overlaps, and output collisions,
then exclusively creates the package. The new package must inherit the trusted
ACL before browser launch. Existing no-delete-share handles continue to protect
the workspace and package roots from replacement, and package sealing rejects
unexpected reparse points. Post-create failure may remove only the
identity-matching empty directory made by this invocation; recursive cleanup of
an unexpected package path is never used.

This is proportionate isolation for controlled acquisition on a dedicated
Windows development machine. It protects against accidental path mistakes,
existing redirections, output collisions, and interference by other
non-administrative users. It does not claim resistance to a malicious process
running as the same trusted Windows account, administrator interference, or a
compromised host. Ordinary descendant path writes are acceptable only within
that explicit threat model; universal filesystem-race protection is not
claimed.

Actual acquisition fails closed outside Windows because enforced stable
directory-handle reservation is currently Windows-specific. This is a documented
platform limitation, not a weaker fallback.

Source, tooling, dependencies, and immutable v1 identities are checked before
reservation, before browser execution, and after capture. A successful package
is sealed with canonical
`path<TAB>sha256<TAB>size<LF>` inventory data and remains
`ACQUIRED_PENDING_TECHNICAL_CHECK`. It does not claim technical validation,
independent review, authoritative approval, or production-loader compatibility.

The existing Booking loader remains unchanged and continues to trust only:

```text
accessgraph-booking-batch-c-four-destination-references-4c1559c2-v1
```

A future task must acquire the v2 package, perform technical and independent
review, and then add an explicit reviewed package identity before production
validation can consume the new captures.

## Verification

Security-focused tests cover protected-workspace ACL acceptance and inheritance,
rejection of broad Users modify access, exclusive package creation, complete
installed-byte Vite dependency closure, unrelated-package exclusion, and exact
Chromium launch-path selection without launching Chromium. Existing preflight,
identity, packaging, v1-preservation, Booking graph-support, and Batch C
compatibility checks completed with `90 passed, 2 skipped, 4 deselected`. The
driver selection contributed `37 passed, 2 skipped, 4 deselected`; the five
security-correction tests passed separately. Windows symlink creation is still
unavailable to the test account with WinError 1314. The four deselected tests
exercise adversarial same-user directory replacement and remain outside the
proportionate threat model; no privilege bypass was attempted.

No browser evidence acquisition was performed and no external v2 package was
created. The original external package remains intact. The earlier 15 untracked
checkpoint files remain byte-identical and retain their independently reproduced
tree, patch, and inventory identities, including the documented predecessor
inventory-reporting discrepancy.
