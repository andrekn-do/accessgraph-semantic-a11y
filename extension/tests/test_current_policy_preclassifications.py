import json

import pytest

from extension.tools import current_policy_validation as policy


FIELD = "preclassified_insufficient_evidence"
CASE = "fp-sem-029"
MANIFEST = {"cases": [{"case_id": CASE}]}


def test_explicit_empty_preclassification_list_requires_no_pending_graph_cases(monkeypatch):
  graph = {CASE: {"strategy": "paired_transition_invariants"}}
  monkeypatch.setattr(policy, "load_graph_validation_requirements", lambda: graph)
  assert policy.load_preclassified_insufficient_evidence({FIELD: []}, MANIFEST) == {}

  graph[CASE]["strategy"] = "review_required"
  with pytest.raises(policy.ManifestIntegrityError, match=r"missing=\['fp-sem-029'\]"):
    policy.load_preclassified_insufficient_evidence({FIELD: []}, MANIFEST)


@pytest.mark.parametrize("plan", [{}, {FIELD: None}, {FIELD: {}}])
def test_preclassification_list_must_still_be_declared_and_well_formed(plan):
  with pytest.raises(policy.ManifestIntegrityError, match=f"must declare {FIELD}"):
    policy.load_preclassified_insufficient_evidence(plan, MANIFEST)


def test_historical_preclassification_requires_exact_matching_authority(tmp_path, monkeypatch):
  authority = tmp_path / "authority.json"
  authority.write_text(json.dumps({"case_id": CASE, "status": "INSUFFICIENT_EVIDENCE"}),
                       encoding="utf-8")
  monkeypatch.setattr(policy, "ARTIFACT_VALIDATION_ROOT", tmp_path)
  monkeypatch.setattr(policy, "load_graph_validation_requirements",
                      lambda: {CASE: {"strategy": "review_required"}})
  entry = {"case_id": CASE, "reason": "Missing independent destination.", "authority": authority.name}
  assert policy.load_preclassified_insufficient_evidence({FIELD: [entry]}, MANIFEST) == {
    CASE: {"reason": entry["reason"], "authority": authority.name}
  }
  with pytest.raises(policy.ManifestIntegrityError, match="duplicate preclassified case"):
    policy.load_preclassified_insufficient_evidence({FIELD: [entry, entry]}, MANIFEST)
  with pytest.raises(policy.ManifestIntegrityError, match="not an active case"):
    policy.load_preclassified_insufficient_evidence(
      {FIELD: [{**entry, "case_id": "fp-sem-063"}]}, MANIFEST)
  authority.write_text(json.dumps({"case_id": CASE, "status": "PASS"}), encoding="utf-8")
  with pytest.raises(policy.ManifestIntegrityError, match="does not record .* as insufficient"):
    policy.load_preclassified_insufficient_evidence({FIELD: [entry]}, MANIFEST)
