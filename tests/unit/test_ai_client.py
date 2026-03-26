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
