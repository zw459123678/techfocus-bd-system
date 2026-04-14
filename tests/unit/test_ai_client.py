from app import ai_client


def test_generate_text_routes_to_gemini(monkeypatch):
    monkeypatch.setattr(ai_client, 'AI_PROVIDER', 'gemini')
    monkeypatch.setattr(ai_client, '_gemini_generate', lambda prompt: 'gemini-ok')

    assert ai_client.generate_text('hello') == 'gemini-ok'



def test_generate_json_routes_to_openai_and_parses_code_fence(monkeypatch):
    monkeypatch.setattr(ai_client, 'AI_PROVIDER', 'openai')
    monkeypatch.setattr(ai_client, '_openai_generate', lambda prompt, json_mode=False: '```json\n{"ok": true}\n```')

    assert ai_client.generate_json('hello') == {'ok': True}



def test_generate_text_allows_explicit_provider_override(monkeypatch):
    monkeypatch.setattr(ai_client, 'AI_PROVIDER', 'gemini')
    monkeypatch.setattr(ai_client, '_openai_generate', lambda prompt, json_mode=False: 'openai-ok')

    assert ai_client.generate_text('hello', provider='openai') == 'openai-ok'


def test_generate_text_routes_to_claude(monkeypatch):
    monkeypatch.setattr(ai_client, 'AI_PROVIDER', 'claude')
    monkeypatch.setattr(ai_client, '_claude_generate', lambda prompt, json_mode=False: 'claude-ok')

    assert ai_client.generate_text('hello') == 'claude-ok'


def test_generate_json_routes_to_claude(monkeypatch):
    monkeypatch.setattr(ai_client, 'AI_PROVIDER', 'claude')
    monkeypatch.setattr(ai_client, '_claude_generate', lambda prompt, json_mode=False: '{"ok": true}')

    assert ai_client.generate_json('hello') == {'ok': True}


def test_generate_text_falls_back_from_gemini_to_claude(monkeypatch):
    monkeypatch.setattr(ai_client, 'AI_PROVIDER', 'gemini')
    monkeypatch.setattr(ai_client, 'CLAUDE_API_KEY', 'claude-key')
    monkeypatch.setattr(ai_client, 'OPENAI_API_KEY', '')
    monkeypatch.setattr(ai_client, '_gemini_generate', lambda prompt: (_ for _ in ()).throw(RuntimeError('429 quota exceeded')))
    monkeypatch.setattr(ai_client, '_claude_generate', lambda prompt, json_mode=False: 'claude-fallback')

    assert ai_client.generate_text('hello') == 'claude-fallback'


def test_generate_text_falls_back_from_claude_to_gemini(monkeypatch):
    monkeypatch.setattr(ai_client, 'AI_PROVIDER', 'claude')
    monkeypatch.setattr(ai_client, 'GEMINI_API_KEY', 'gemini-key')
    monkeypatch.setattr(ai_client, 'OPENAI_API_KEY', '')
    monkeypatch.setattr(
        ai_client,
        '_claude_generate',
        lambda prompt, json_mode=False: (_ for _ in ()).throw(RuntimeError('429 too many requests')),
    )
    monkeypatch.setattr(ai_client, '_gemini_generate', lambda prompt: 'gemini-fallback')

    assert ai_client.generate_text('hello') == 'gemini-fallback'


def test_generate_json_falls_back_from_claude_to_gemini(monkeypatch):
    monkeypatch.setattr(ai_client, 'AI_PROVIDER', 'claude')
    monkeypatch.setattr(ai_client, 'GEMINI_API_KEY', 'gemini-key')
    monkeypatch.setattr(ai_client, 'OPENAI_API_KEY', '')
    monkeypatch.setattr(
        ai_client,
        '_claude_generate',
        lambda prompt, json_mode=False: (_ for _ in ()).throw(RuntimeError('429 too many requests')),
    )
    monkeypatch.setattr(ai_client, '_gemini_generate', lambda prompt: '{"ok": true}')

    assert ai_client.generate_json('hello') == {'ok': True}


def test_generate_text_falls_back_from_claude_credit_error_to_gemini(monkeypatch):
    monkeypatch.setattr(ai_client, 'AI_PROVIDER', 'claude')
    monkeypatch.setattr(ai_client, 'GEMINI_API_KEY', 'gemini-key')
    monkeypatch.setattr(ai_client, 'OPENAI_API_KEY', '')
    monkeypatch.setattr(
        ai_client,
        '_claude_generate',
        lambda prompt, json_mode=False: (_ for _ in ()).throw(
            RuntimeError('400 invalid_request_error: Your credit balance is too low to access the Anthropic API. Please go to Plans & Billing to upgrade or purchase credits.')
        ),
    )
    monkeypatch.setattr(ai_client, '_gemini_generate', lambda prompt: 'gemini-fallback')

    assert ai_client.generate_text('hello') == 'gemini-fallback'


def test_claude_generate_raises_runtime_error_with_api_message(monkeypatch):
    monkeypatch.setattr(ai_client, 'CLAUDE_API_KEY', 'claude-key')

    class _Resp:
        ok = False
        status_code = 400
        text = '{"type":"error"}'

        def json(self):
            return {
                'error': {
                    'type': 'invalid_request_error',
                    'message': 'Your credit balance is too low to access the Anthropic API.',
                }
            }

    monkeypatch.setattr(ai_client.requests, 'post', lambda *args, **kwargs: _Resp())

    try:
        ai_client._claude_generate('hello')
    except RuntimeError as exc:
        assert 'credit balance is too low' in str(exc).lower()
        assert 'invalid_request_error' in str(exc).lower()
    else:
        raise AssertionError('Expected RuntimeError')


def test_generate_field_result_text_builds_targeted_prompt(monkeypatch):
    captured = {}

    def _fake_generate_text(prompt, provider=None):
        captured['prompt'] = prompt
        captured['provider'] = provider
        return 'field-output'

    monkeypatch.setattr(ai_client, 'generate_text', _fake_generate_text)

    result = ai_client.generate_field_result(
        'executive_summary',
        {'title': 'Example opportunity'},
        instructions='Keep it short.',
        provider='claude',
    )

    assert result == 'field-output'
    assert 'Target field: executive_summary' in captured['prompt']
    assert 'Example opportunity' in captured['prompt']
    assert captured['provider'] == 'claude'


def test_generate_field_result_json_unwraps_named_field(monkeypatch):
    monkeypatch.setattr(
        ai_client,
        'generate_json',
        lambda prompt, provider=None: {
            'technical_capability_matrix': {'rows': [['A', 'B', 'C']]},
        },
    )

    result = ai_client.generate_field_result(
        'technical_capability_matrix',
        {'title': 'Example opportunity'},
        output_kind='json',
    )

    assert result == {'rows': [['A', 'B', 'C']]}


def test_generate_field_result_uses_cached_shared_context_prompt(monkeypatch):
    captured = {}

    def _fake_generate_text(prompt, provider=None):
        captured['prompt'] = prompt
        captured['provider'] = provider
        return 'field-output'

    monkeypatch.setattr(ai_client, 'generate_text', _fake_generate_text)

    result = ai_client.generate_field_result(
        'capability_summary',
        {
            '_shared_context': {'title': 'Example opportunity', 'agency': 'DOE'},
            'response_mode': 'concise',
        },
        provider='claude',
    )

    assert result == 'field-output'
    assert captured['provider'] == 'claude'
    assert isinstance(captured['prompt'], dict)
    assert captured['prompt']['cache_control'] == {'type': 'ephemeral'}
    assert 'Example opportunity' in captured['prompt']['system']
    assert 'response_mode' in captured['prompt']['user']


def test_capture_token_usage_collects_and_summarizes_records():
    with ai_client.capture_token_usage() as records:
        ai_client._record_token_usage(
            ai_client.TokenUsageRecord(
                provider='claude',
                model='claude-sonnet-4',
                input_tokens=120,
                output_tokens=45,
            )
        )
        ai_client._record_token_usage(
            ai_client.TokenUsageRecord(
                provider='claude',
                model='claude-sonnet-4',
                input_tokens=80,
                output_tokens=30,
                cache_read_input_tokens=10,
            )
        )

    summary = ai_client.summarize_token_usage(records)

    assert summary['request_count'] == 2
    assert summary['input_tokens'] == 200
    assert summary['output_tokens'] == 75
    assert summary['cache_read_input_tokens'] == 10
    assert summary['total_tokens'] == 285
    assert summary['by_provider']['claude']['request_count'] == 2
    assert summary['by_model']['claude:claude-sonnet-4']['total_tokens'] == 285
