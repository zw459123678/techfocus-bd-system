import json
import warnings
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from threading import Lock
from typing import Any, Dict, Iterator, List, Literal, Optional

import requests

from app.common.config import (
    AI_PROVIDER,
    CLAUDE_API_KEY,
    CLAUDE_BASE_URL,
    CLAUDE_MODEL,
    GEMINI_API_KEY,
    GEMINI_MODEL,
    OPENAI_API_KEY,
    OPENAI_BASE_URL,
    OPENAI_MODEL,
)
from app.common.type_models.serialization import to_serializable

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


@dataclass(frozen=True)
class TokenUsageRecord:
    provider: str
    model: str
    input_tokens: int = 0
    output_tokens: int = 0
    cache_creation_input_tokens: int = 0
    cache_read_input_tokens: int = 0

    @property
    def total_tokens(self) -> int:
        return (
            self.input_tokens
            + self.output_tokens
            + self.cache_creation_input_tokens
            + self.cache_read_input_tokens
        )


_TOKEN_USAGE_SINK: ContextVar[Optional[List[TokenUsageRecord]]] = ContextVar('_TOKEN_USAGE_SINK', default=None)
_GLOBAL_TOKEN_USAGE_SINK: Optional[List[TokenUsageRecord]] = None
_GLOBAL_TOKEN_USAGE_LOCK = Lock()


def _strip_code_fence(text: str) -> str:
    raw = (text or '').strip()
    if raw.startswith('```json'):
        return raw[7:-3].strip()
    if raw.startswith('```'):
        return raw[3:-3].strip()
    return raw


def _flatten_prompt_text(prompt: Any) -> str:
    if isinstance(prompt, str):
        return prompt
    if isinstance(prompt, dict):
        parts: List[str] = []
        system_text = str(prompt.get('system') or '').strip()
        user_text = str(prompt.get('user') or '').strip()
        if system_text:
            parts.append(system_text)
        if user_text:
            parts.append(user_text)
        return '\n\n'.join(parts)
    if isinstance(prompt, list):
        parts = []
        for item in prompt:
            if isinstance(item, dict) and item.get('type') == 'text':
                text = str(item.get('text') or '').strip()
                if text:
                    parts.append(text)
        return '\n\n'.join(parts)
    return str(prompt or '')


def _json_only_prompt(prompt: str) -> str:
    return (
        f"{prompt.rstrip()}\n\n"
        "Return only a valid JSON object. Do not include markdown fences, commentary, or extra text."
    )


def _record_token_usage(record: TokenUsageRecord) -> None:
    sink = _TOKEN_USAGE_SINK.get()
    if sink is not None:
        sink.append(record)
        return
    global _GLOBAL_TOKEN_USAGE_SINK
    if _GLOBAL_TOKEN_USAGE_SINK is not None:
        with _GLOBAL_TOKEN_USAGE_LOCK:
            if _GLOBAL_TOKEN_USAGE_SINK is not None:
                _GLOBAL_TOKEN_USAGE_SINK.append(record)


def _extract_http_error_message(response: requests.Response) -> str:
    try:
        payload = response.json()
        error = payload.get('error') or {}
        message = str(error.get('message') or '').strip()
        error_type = str(error.get('type') or '').strip()
        if message and error_type:
            return f'{response.status_code} {error_type}: {message}'
        if message:
            return f'{response.status_code}: {message}'
    except Exception:
        pass
    text = (response.text or '').strip()
    if text:
        return f'{response.status_code}: {text[:1000]}'
    return f'{response.status_code}: HTTP request failed'


@contextmanager
def capture_token_usage() -> Iterator[List[TokenUsageRecord]]:
    records: List[TokenUsageRecord] = []
    global _GLOBAL_TOKEN_USAGE_SINK
    token = _TOKEN_USAGE_SINK.set(records)
    with _GLOBAL_TOKEN_USAGE_LOCK:
        _GLOBAL_TOKEN_USAGE_SINK = records
    try:
        yield records
    finally:
        with _GLOBAL_TOKEN_USAGE_LOCK:
            _GLOBAL_TOKEN_USAGE_SINK = None
        _TOKEN_USAGE_SINK.reset(token)


def summarize_token_usage(records: List[TokenUsageRecord]) -> Dict[str, Any]:
    summary: Dict[str, Any] = {
        'request_count': len(records),
        'input_tokens': 0,
        'output_tokens': 0,
        'cache_creation_input_tokens': 0,
        'cache_read_input_tokens': 0,
        'total_tokens': 0,
        'by_provider': {},
        'by_model': {},
    }
    for record in records:
        summary['input_tokens'] += record.input_tokens
        summary['output_tokens'] += record.output_tokens
        summary['cache_creation_input_tokens'] += record.cache_creation_input_tokens
        summary['cache_read_input_tokens'] += record.cache_read_input_tokens
        summary['total_tokens'] += record.total_tokens

        provider_bucket = summary['by_provider'].setdefault(
            record.provider,
            {'request_count': 0, 'input_tokens': 0, 'output_tokens': 0, 'total_tokens': 0},
        )
        provider_bucket['request_count'] += 1
        provider_bucket['input_tokens'] += record.input_tokens
        provider_bucket['output_tokens'] += record.output_tokens
        provider_bucket['total_tokens'] += record.total_tokens

        model_key = f'{record.provider}:{record.model}'
        model_bucket = summary['by_model'].setdefault(
            model_key,
            {'request_count': 0, 'input_tokens': 0, 'output_tokens': 0, 'total_tokens': 0},
        )
        model_bucket['request_count'] += 1
        model_bucket['input_tokens'] += record.input_tokens
        model_bucket['output_tokens'] += record.output_tokens
        model_bucket['total_tokens'] += record.total_tokens
    return summary


def _gemini_generate(prompt: Any) -> str:
    import google.generativeai as genai

    if not GEMINI_API_KEY:
        raise RuntimeError('GEMINI_API_KEY is not configured.')
    genai.configure(api_key=GEMINI_API_KEY)
    model = genai.GenerativeModel(GEMINI_MODEL)
    response = model.generate_content(_flatten_prompt_text(prompt))
    usage_metadata = getattr(response, 'usage_metadata', None)
    if usage_metadata is not None:
        _record_token_usage(
            TokenUsageRecord(
                provider='gemini',
                model=GEMINI_MODEL,
                input_tokens=int(getattr(usage_metadata, 'prompt_token_count', 0) or 0),
                output_tokens=int(getattr(usage_metadata, 'candidates_token_count', 0) or 0),
            )
        )
    return getattr(response, 'text', '').strip()


def _openai_generate(prompt: Any, json_mode: bool = False) -> str:
    if not OPENAI_API_KEY:
        raise RuntimeError('OPENAI_API_KEY is not configured.')

    payload: Dict[str, Any] = {
        'model': OPENAI_MODEL,
        'messages': [
            {
                'role': 'user',
                'content': _flatten_prompt_text(prompt),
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
    usage = data.get('usage') or {}
    _record_token_usage(
        TokenUsageRecord(
            provider='openai',
            model=str(data.get('model') or OPENAI_MODEL),
            input_tokens=int(usage.get('prompt_tokens', 0) or 0),
            output_tokens=int(usage.get('completion_tokens', 0) or 0),
        )
    )
    return ((data.get('choices') or [{}])[0].get('message') or {}).get('content', '').strip()


def _claude_generate(prompt: Any, json_mode: bool = False) -> str:
    if not CLAUDE_API_KEY:
        raise RuntimeError('CLAUDE_API_KEY is not configured.')

    payload: Dict[str, Any] = {
        'model': CLAUDE_MODEL,
        'max_tokens': 4096,
        'messages': [],
    }
    if isinstance(prompt, dict) and ('system' in prompt or 'user' in prompt):
        system_text = str(prompt.get('system') or '').strip()
        user_text = str(prompt.get('user') or '').strip()
        if json_mode:
            user_text = _json_only_prompt(user_text)
        if system_text:
            system_block: Dict[str, Any] = {'type': 'text', 'text': system_text}
            if prompt.get('cache_control'):
                system_block['cache_control'] = prompt['cache_control']
            payload['system'] = [system_block]
        payload['messages'] = [
            {
                'role': 'user',
                'content': user_text,
            }
        ]
    else:
        user_text = _flatten_prompt_text(prompt)
        payload['messages'] = [
            {
                'role': 'user',
                'content': _json_only_prompt(user_text) if json_mode else user_text,
            }
        ]

    response = requests.post(
        f"{CLAUDE_BASE_URL.rstrip('/')}/messages",
        headers={
            'x-api-key': CLAUDE_API_KEY,
            'anthropic-version': '2023-06-01',
            'anthropic-beta': 'prompt-caching-2024-07-31',
            'content-type': 'application/json',
        },
        json=payload,
        timeout=120,
    )
    if not response.ok:
        raise RuntimeError(_extract_http_error_message(response))
    payload = response.json()
    usage = payload.get('usage') or {}
    _record_token_usage(
        TokenUsageRecord(
            provider='claude',
            model=str(payload.get('model') or CLAUDE_MODEL),
            input_tokens=int(usage.get('input_tokens', 0) or 0),
            output_tokens=int(usage.get('output_tokens', 0) or 0),
            cache_creation_input_tokens=int(usage.get('cache_creation_input_tokens', 0) or 0),
            cache_read_input_tokens=int(usage.get('cache_read_input_tokens', 0) or 0),
        )
    )
    content = payload.get('content') or []
    text_parts = [item.get('text', '') for item in content if isinstance(item, dict) and item.get('type') == 'text']
    return '\n'.join(part for part in text_parts if part).strip()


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


def _gemini_quota_fallback_provider() -> Optional[str]:
    if CLAUDE_API_KEY:
        return 'claude'
    if OPENAI_API_KEY:
        return 'openai'
    return None


def _is_retryable_provider_quota_error(exc: Exception) -> bool:
    message = str(exc).lower()
    return any(token in message for token in [
        '429',
        'quota exceeded',
        'credit balance is too low',
        'insufficient credits',
        'plans & billing',
        'billing',
        'storagequotaexceeded',
        'resourceexhausted',
        'rate limit',
        'rate-limits',
        'too many requests',
        'overloaded_error',
        'retry in',
    ])


def _provider_fallback_chain(provider: str) -> List[str]:
    candidates: List[str] = []
    if provider == 'claude':
        if GEMINI_API_KEY:
            candidates.append('gemini')
        if OPENAI_API_KEY:
            candidates.append('openai')
    elif provider == 'openai':
        if CLAUDE_API_KEY:
            candidates.append('claude')
        if GEMINI_API_KEY:
            candidates.append('gemini')
    elif provider == 'gemini':
        if CLAUDE_API_KEY:
            candidates.append('claude')
        if OPENAI_API_KEY:
            candidates.append('openai')
    return candidates


def _generate_with_fallback(prompt: Any, provider: str, *, json_mode: bool = False) -> str:
    try:
        return _generate_with_provider(prompt, provider, json_mode=json_mode)
    except Exception as exc:
        if provider == 'gemini' and _is_retryable_gemini_quota_error(exc):
            fallback_provider = _gemini_quota_fallback_provider()
            if fallback_provider:
                print(
                    f'Gemini unavailable ({exc}); falling back to '
                    f'{fallback_provider.capitalize()} for '
                    f'{"JSON" if json_mode else "text"} generation.'
                )
                return _generate_with_provider(prompt, fallback_provider, json_mode=json_mode)
        if _is_retryable_provider_quota_error(exc):
            for fallback_provider in _provider_fallback_chain(provider):
                try:
                    print(
                        f'{provider.capitalize()} unavailable ({exc}); falling back to '
                        f'{fallback_provider.capitalize()} for '
                        f'{"JSON" if json_mode else "text"} generation.'
                    )
                    return _generate_with_provider(prompt, fallback_provider, json_mode=json_mode)
                except Exception as fallback_exc:
                    if not _is_retryable_provider_quota_error(fallback_exc):
                        raise
            raise
        raise


def _generate_with_provider(prompt: Any, provider: str, *, json_mode: bool = False) -> str:
    if provider == 'openai':
        return _openai_generate(prompt, json_mode=json_mode)
    if provider == 'claude':
        return _claude_generate(prompt, json_mode=json_mode)
    if provider == 'gemini':
        return _gemini_generate(prompt)
    raise ValueError(f'Unsupported AI provider: {provider}')


def generate_text(prompt: Any, provider: Optional[str] = None) -> str:
    active_provider = (provider or AI_PROVIDER or 'gemini').strip().lower()
    if active_provider in {'openai', 'claude', 'gemini'}:
        return _generate_with_fallback(prompt, active_provider, json_mode=False)
    raise ValueError(f'Unsupported AI provider: {active_provider}')


def generate_json(prompt: Any, provider: Optional[str] = None) -> Dict[str, Any]:
    active_provider = (provider or AI_PROVIDER or 'gemini').strip().lower()
    if active_provider not in {'openai', 'claude', 'gemini'}:
        raise ValueError(f'Unsupported AI provider: {active_provider}')
    text = _generate_with_fallback(prompt, active_provider, json_mode=True)
    return json.loads(_strip_code_fence(text))


def generate_field_result(
    field_name: str,
    context: Dict[str, Any],
    *,
    output_kind: Literal['text', 'json'] = 'text',
    instructions: str = '',
    provider: Optional[str] = None,
) -> Any:
    normalized_context = to_serializable(context) or {}
    shared_context = normalized_context.pop('_shared_context', None)
    shared_prompt = None
    if shared_context is not None:
        shared_prompt = (
            "Shared context for a single proposal/capture opportunity.\n\n"
            "Use this as the stable factual base for all field generation requests in this opportunity.\n\n"
            "Shared Context JSON:\n"
            f"{json.dumps(to_serializable(shared_context) or {}, ensure_ascii=False, indent=2)[:20000]}\n\n"
            "Shared Rules:\n"
            "- Reuse this shared context consistently across requests.\n"
            "- Do not invent facts not supported by the shared context.\n"
        )
    prompt = (
        "Generate one field value for a proposal/capture workflow.\n\n"
        f"Target field: {field_name}\n"
        f"Requested output kind: {output_kind}\n\n"
        "Request Context JSON:\n"
        f"{json.dumps(normalized_context, ensure_ascii=False, indent=2)[:12000]}\n\n"
        "Rules:\n"
        "- Use only facts supported by the provided context.\n"
        "- If the context is incomplete, keep the result conservative and explicitly note gaps.\n"
        "- Do not include commentary about your process.\n"
    )
    if instructions:
        prompt += f"- Extra instructions: {instructions.strip()}\n"

    if output_kind == 'json':
        prompt += (
            "\nReturn a JSON object with exactly one top-level key named "
            f"\"{field_name}\". The value must be the generated field result."
        )
        request_prompt: Any = prompt
        if shared_prompt:
            request_prompt = {
                'system': shared_prompt,
                'user': prompt,
                'cache_control': {'type': 'ephemeral'},
            }
        payload = generate_json(request_prompt, provider=provider)
        return payload.get(field_name, payload)

    prompt += f"\nReturn only the content for the field \"{field_name}\"."
    request_prompt = prompt
    if shared_prompt:
        request_prompt = {
            'system': shared_prompt,
            'user': prompt,
            'cache_control': {'type': 'ephemeral'},
        }
    return generate_text(request_prompt, provider=provider)


def generate_field_text(
    field_name: str,
    context: Dict[str, Any],
    *,
    instructions: str = '',
    provider: Optional[str] = None,
) -> str:
    return str(
        generate_field_result(
            field_name,
            context,
            output_kind='text',
            instructions=instructions,
            provider=provider,
        )
    )


def generate_field_json(
    field_name: str,
    context: Dict[str, Any],
    *,
    instructions: str = '',
    provider: Optional[str] = None,
) -> Any:
    return generate_field_result(
        field_name,
        context,
        output_kind='json',
        instructions=instructions,
        provider=provider,
    )
