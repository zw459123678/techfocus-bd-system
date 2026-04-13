from app.common import types
from app.common.type_models import opportunity, pipeline, proposals, rules, serialization


def test_common_types_reexports_domain_models():
    assert types.ClassificationResult is rules.ClassificationResult
    assert types.SubmissionPackageResult is proposals.SubmissionPackageResult
    assert types.CanonicalOpportunityResult is opportunity.CanonicalOpportunityResult
    assert types.ProcessingContextResult is pipeline.ProcessingContextResult
    assert types.to_serializable is serialization.to_serializable
