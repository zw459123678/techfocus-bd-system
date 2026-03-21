import json
import hashlib


def first_nonempty(*values):
    for value in values:
        if value:
            return value
    return ''


def normalize_date(value):
    if not value:
        return None
    text = str(value).strip()
    return text[:10] if len(text) >= 10 else text


def clean_html_text(raw_text):
    if not raw_text:
        return ''
    text = str(raw_text)
    text = text.replace('&nbsp;', ' ')
    text = text.replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>')
    text = text.replace('<br>', '\n').replace('<br/>', '\n').replace('<br />', '\n')
    text = text.replace('</p>', '\n\n')
    while '<' in text and '>' in text:
        start = text.find('<')
        end = text.find('>', start)
        if end == -1:
            break
        text = text[:start] + text[end + 1:]
    text = '\n'.join(line.strip() for line in text.splitlines())
    while '\n\n\n' in text:
        text = text.replace('\n\n\n', '\n\n')
    return text.strip()


def extract_contact(record):
    contacts = record.get('pointOfContact') or record.get('pointOfContacts') or []
    if isinstance(contacts, dict):
        contacts = [contacts]
    if contacts:
        contact = contacts[0] or {}
        name = first_nonempty(contact.get('fullName'), contact.get('name'))
        email = first_nonempty(contact.get('email'), contact.get('emailAddress'))
        return name, email
    return '', ''


def compute_content_hash(payload):
    normalized = json.dumps(payload, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(normalized.encode('utf-8')).hexdigest()


def normalize_win_probability_value(win_probability):
    mapping = {
        'high': 0.75,
        'medium': 0.5,
        'low': 0.25,
    }
    if win_probability is None:
        return None
    text = str(win_probability).strip().lower()
    if text in mapping:
        return mapping[text]
    try:
        value = float(text)
        if value > 1:
            value = value / 100.0
        return max(0.0, min(1.0, value))
    except Exception:
        return None
