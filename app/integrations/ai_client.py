import json
import warnings
from typing import Any, Dict, Optional

import requests

from app.common.config import AI_PROVIDER, GEMINI_API_KEY, GEMINI_MODEL, OPENAI_API_KEY, OPENAI_BASE_URL, OPENAI_MODEL

warnings.filterwarnings(
    "ignore",
    message=r".*google\.generativeai.*has ended.*",
    category=FutureWarning,
)
warnings.filterwarnings(
    "ignore",
    message=r".*All support for the `google\.generativeai` package has ended.*",
    category=FutureWarning,
)


def _strip_code_fence(text: str) -> str:
    raw = (text or '').strip()
    if raw.startswith('```json'):
        return raw[7:-3].strip()
    if raw.startswith('```'):
        return raw[3:-3].strip()
    return raw


def _gemini_generate(prompt: str) -> str:
    import google.generativeai as genai

    if not GEMINI_API_KEY:
        raise RuntimeError('GEMINI_API_KEY is not configured.')
    genai.configure(api_key=GEMINI_API_KEY)
    model = genai.GenerativeModel(GEMINI_MODEL)
    response = model.generate_content(prompt)
    return getattr(response, 'text', '').strip()


def _openai_generate(prompt: str, json_mode: bool = False) -> str:
    if not OPENAI_API_KEY:
        raise RuntimeError('OPENAI_API_KEY is not configured.')

    payload: Dict[str, Any] = {
        'model': OPENAI_MODEL,
        'messages': [
            {
                'role': 'user',
                'content': prompt,
            }
        ],
    }
    if json_mode:
        payload['response_format'] = {'type': 'json_object'}

    response = requests.post(
        f"{OPENAI_BASE_URL.rstrip('/')}/chat/completions",
        headers={
            'Authorization': f'Bearer {OPENAI_API_KEY}',
            'Content-Type': 'application/json',
        },
        json=payload,
        timeout=120,
    )
    response.raise_for_status()
    data = response.json()
    return ((data.get('choices') or [{}])[0].get('message') or {}).get('content', '').strip()


def _is_retryable_gemini_quota_error(exc: Exception) -> bool:
    message = str(exc).lower()
    return any(token in message for token in [
        'quota exceeded',
        'resourceexhausted',
        '429',
        'rate limit',
        'rate-limits',
        'generate_requests_per_model_per_day',
        'retry in',
    ])


def generate_text(prompt: str, provider: Optional[str] = None) -> str:
    active_provider = (provider or AI_PROVIDER or 'gemini').strip().lower()
    if active_provider == 'openai':
        return _openai_generate(prompt, json_mode=False)
    if active_provider == 'gemini':
        try:
            return _gemini_generate(prompt)
        except Exception as exc:
            if OPENAI_API_KEY and _is_retryable_gemini_quota_error(exc):
                print(f'Gemini unavailable ({exc}); falling back to OpenAI for text generation.')
                return _openai_generate(prompt, json_mode=False)
            raise
    raise ValueError(f'Unsupported AI provider: {active_provider}')


def generate_json(prompt: str, provider: Optional[str] = None) -> Dict[str, Any]:
    active_provider = (provider or AI_PROVIDER or 'gemini').strip().lower()
    if active_provider == 'openai':
        text = _openai_generate(prompt, json_mode=True)
    elif active_provider == 'gemini':
        try:
            text = _gemini_generate(prompt)
        except Exception as exc:
            if OPENAI_API_KEY and _is_retryable_gemini_quota_error(exc):
                print(f'Gemini unavailable ({exc}); falling back to OpenAI for JSON generation.')
                text = _openai_generate(prompt, json_mode=True)
            else:
                raise
    else:
        raise ValueError(f'Unsupported AI provider: {active_provider}')
    return json.loads(_strip_code_fence(text))
