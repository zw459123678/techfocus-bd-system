from app.opportunity.requirement_extractor import extract_requirements


def test_extract_requirements_captures_named_products_delivery_and_credentials():
    result = extract_requirements(
        'RPA Bot Development',
        'Contractor shall provide UiPath support.',
        'Personnel must have UiPath certification. Work includes OCONUS support in Germany and FAA Part 107 certified drone operations.',
    )

    assert 'uipath' in result['named_products']
    assert 'oconus' in result['delivery_model_keywords']
    assert 'faa part 107' in result['mandatory_credentials']


def test_extract_requirements_captures_full_and_open_timing_and_onsite_percent():
    result = extract_requirements(
        'DNFSB IT Support Services',
        'Industry Day notice for Full and Open competition.',
        'Remote 10% / Onsite 90%. Personnel require Public Trust and 8140 compliance. Questions due March 13.',
    )

    assert 'full and open' in result['competition_terms']
    assert 'industry day' in result['timing_signals']
    assert result['onsite_percent'] == 90
    assert 'public trust' in result['mandatory_credentials']
