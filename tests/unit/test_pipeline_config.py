from app.pipeline.pipeline_config import QUERY_BUNDLES, SET_ASIDE_VARIANTS


def test_query_bundles_include_high_value_security_and_ai_terms():
    flattened = {keyword for bundle in QUERY_BUNDLES for keyword in bundle}

    assert {'cmmc', 'c3pao', 'cyber compliance'} <= flattened
    assert {'fedramp', 'security authorization', 'continuous monitoring'} <= flattened
    assert {'penetration testing', 'isso', 'issm'} <= flattened
    assert {'machine learning', 'predictive analytics', 'natural language processing'} <= flattened
    assert {'data governance', 'data modernization', 'knowledge management'} <= flattened


def test_primary_query_matrix_stays_bounded():
    assert len(QUERY_BUNDLES) * len(SET_ASIDE_VARIANTS) <= 60
