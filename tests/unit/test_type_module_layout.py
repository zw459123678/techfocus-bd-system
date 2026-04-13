from app.common import types
from app.common.type_models import opportunity, pipeline, proposals, rules, serialization


def test_common_types_reexports_domain_models():
    assert types.ClassificationResult is rules.ClassificationResult
    assert types.SubmissionPackageResult is proposals.SubmissionPackageResult
    assert types.CanonicalOpportunityResult is opportunity.CanonicalOpportunityResult
    assert types.ProcessingContextResult is pipeline.ProcessingContextResult
    assert types.to_serializable is serialization.to_serializable


def test_common_types_reexports_ensure_helpers():
    assert types.ensure_classification_result is rules.ensure_classification_result
    assert types.ensure_submission_package_result is proposals.ensure_submission_package_result
    assert types.ensure_canonical_opportunity_result is opportunity.ensure_canonical_opportunity_result
    assert types.ensure_workflow_state_result is pipeline.ensure_workflow_state_result
